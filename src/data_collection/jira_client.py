"""
Jira API client for the Sprint Tracking Agent.

Implements Task 3.1-3.5 from NEXT_STEPS.md:
- Jira Cloud API-token authentication using HTTP Basic Auth
- Sprint fetching (GET /rest/api/3/board/{boardId}/sprint)
- Issue fetching with pagination (GET /rest/api/3/search)
- Error handling + exponential backoff for 401 / 429 / 5xx / timeouts
- Multi-board fetching in parallel, isolated per-board failures
- Connection pooling via requests.Session

Drop this in as src/data_collection/jira_client.py.

If your project already has src/utils/retry.py and src/models.py, swap the
local fallbacks below (RETRY IMPORT / MODELS IMPORT sections) for your real
imports — the shapes match what NEXT_STEPS.md specifies.
"""
from __future__ import annotations
from src.data_collection.sprint_mapper import map_jira_sprint

import logging
import random
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Callable, Dict, List, Optional, TypeVar

import requests
from requests.auth import HTTPBasicAuth
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry as _Urllib3Retry

logger = logging.getLogger(__name__)

T = TypeVar("T")


# --------------------------------------------------------------------------- #
# RETRY IMPORT (fallback) — replace with `from src.utils.retry import
# retry_with_backoff` if that module already exists in the repo.
# --------------------------------------------------------------------------- #
def retry_with_backoff(
    func: Callable[[], T],
    max_retries: int = 3,
    backoff_factor: float = 2.0,
    initial_delay: float = 1.0,
    retry_on: Callable[[Exception], bool] = lambda e: True,
) -> T:
    """Call func(), retrying with exponential backoff + jitter on failure."""
    delay = initial_delay
    last_exc: Optional[Exception] = None
    for attempt in range(max_retries + 1):
        try:
            return func()
        except Exception as exc:  # noqa: BLE001 - re-raised below if exhausted
            last_exc = exc
            if attempt == max_retries or not retry_on(exc):
                raise
            if isinstance(exc, _RateLimitedTransient):
                sleep_for = exc.retry_after
            else:
                sleep_for = delay + random.uniform(0, delay * 0.1)
            logger.warning(
                "jira_client retry %s/%s after error: %s (sleeping %.1fs)",
                attempt + 1,
                max_retries,
                exc.__class__.__name__,
                sleep_for,
            )
            time.sleep(sleep_for)
            delay *= backoff_factor
    raise last_exc  # pragma: no cover - unreachable, satisfies type checker


# --------------------------------------------------------------------------- #
# MODELS IMPORT (fallback) — replace with `from src.models import
# Sprint, Issue, IssueStatus, TeamMember` if those already exist.
# --------------------------------------------------------------------------- #
@dataclass
class TeamMember:
    account_id: str
    display_name: str
    assigned_points: float = 0.0
    assigned_issue_count: int = 0


@dataclass
class RawSprint:
    id: str
    name: str
    board_id: str
    state: str
    goal: str = ""
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    issues: List[dict] = field(default_factory=list)


class JiraAuthError(Exception):
    """401 Unauthorized — token is missing/invalid. Never includes the token."""


class JiraRateLimitError(Exception):
    """429 after exhausting retries."""


class JiraServerError(Exception):
    """5xx after exhausting retries."""


# --------------------------------------------------------------------------- #
# Client
# --------------------------------------------------------------------------- #
class JiraClient:
    """Thin, defensive wrapper around the Jira Cloud REST API (v3)."""

    STORY_POINTS_FIELD_CANDIDATES = (
        "customfield_10016",  # most common default in Jira Cloud
        "customfield_10004",
        "customfield_10002",
        "customfield_10000",
    )

    def __init__(
        self,
        url: str,
        token: str,
        email: Optional[str] = None,
        timeout: float = 30.0,
        max_retries: int = 3,
        story_points_field: Optional[str] = None,
    ):
        if not url.startswith("https://"):
            raise ValueError("Jira URL must use HTTPS")
        if not token:
            raise ValueError("Jira token is required")
        if not email:
            raise ValueError("Jira account email is required")

        self.base_url = url.rstrip("/")
        self._token = token  # never logged, never included in exception text
        self.timeout = timeout
        self.max_retries = max_retries
        self._thread_local = threading.local()
        self.story_points_field = story_points_field

        self.session = requests.Session()
        adapter = HTTPAdapter(
            pool_connections=10,
            pool_maxsize=10,
            max_retries=_Urllib3Retry(total=0),  # we handle retries ourselves
        )
        self.session.mount("https://", adapter)
        self.session.auth = HTTPBasicAuth(email, self._token)

        self.session.headers.update(
            {
                "Content-Type": "application/json",
                "Accept": "application/json",
            }
        )

    def _get_session(self) -> requests.Session:
        """Return a session dedicated to the current thread."""

        session = getattr(self._thread_local, "session", None)

        if session is None:
            session = requests.Session()

            adapter = HTTPAdapter(
                pool_connections=10,
                pool_maxsize=10,
                max_retries=_Urllib3Retry(total=0),
            )

            session.mount("https://", adapter)
            session.auth = self.session.auth
            session.headers.update(self.session.headers)

            self._thread_local.session = session

        return session

    def _close_thread_session(self) -> None:
        """Close and remove the current thread's Jira session."""

        session = getattr(self._thread_local, "session", None)

        if session is not None:
            session.close()
            del self._thread_local.session

    def close(self) -> None:
        """Close the main Jira session and current thread session."""

        self._close_thread_session()

        if self.session is not None:
            self.session.close()
            self.session = None

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.close()

    def _fetch_board_worker(
        self,
        board_id: str,
        include_issues: bool,
    ):
        """Fetch one board and always close its thread-local session."""

        try:
            return self.fetch_active_sprint(
                board_id,
                include_issues=include_issues,
            )
        finally:
            self._close_thread_session()

    # -- internal request plumbing ------------------------------------- #

    def _request(self, method: str, path: str, **kwargs) -> dict:
        """Internal request entry point; delegates to the request implementation."""
        return self._make_request(method, path, **kwargs)

    def _make_request(self, method: str, path: str, **kwargs) -> dict:
        url = f"{self.base_url}{path}"

        def _do_call() -> dict:
            response = self._get_session().request(
                method,
                url,
                timeout=self.timeout,
                **kwargs,
            )
            if response.status_code == 401:
                logger.error("Jira auth failed (401) for %s %s", method, path)
                raise JiraAuthError("Jira authentication failed (401)")

            if response.status_code == 429:
                retry_after = response.headers.get("Retry-After", "1")
                try:
                    retry_after = max(0.0, float(retry_after))
                except (TypeError, ValueError):
                    retry_after = 1.0

                logger.warning(
                    "Jira rate limited (429), retry-after=%ss",
                    retry_after,
                )
                raise _RateLimitedTransient(retry_after)

            if 500 <= response.status_code < 600:
                logger.warning("Jira server error (%s) for %s %s", response.status_code, method, path)
                raise _ServerErrorTransient(response.status_code)

            response.raise_for_status()
            return response.json() if response.content else {}

        def _retryable(exc: Exception) -> bool:
            return isinstance(
                exc,
                (
                    _RateLimitedTransient,
                    _ServerErrorTransient,
                    requests.exceptions.ConnectionError,
                    requests.exceptions.Timeout,
                ),
            )

        try:
            return retry_with_backoff(
                _do_call,
                max_retries=self.max_retries,
                backoff_factor=2.0,
                initial_delay=1.0,
                retry_on=_retryable,
            )
        except _RateLimitedTransient:
            raise JiraRateLimitError(f"Jira rate limit exceeded after {self.max_retries} retries") from None
        except _ServerErrorTransient as exc:
            raise JiraServerError(f"Jira server error {exc.status_code} after {self.max_retries} retries") from None

    # -- public API ------------------------------------------------------ #

    def fetch_active_sprint(
        self,
        board_id: str,
        include_issues: bool = True,
    ):
        """Fetch and map the active sprint, optionally including its issues."""

        data = self._request(
            "GET",
            f"/rest/agile/1.0/board/{board_id}/sprint",
            params={"state": "active"},
        )

        values = data.get("values", [])

        if not values:
            return None

        sprint_data = values[0]

        issue_data = []
        if include_issues:
            issue_data = self.fetch_sprint_issues(
                str(sprint_data["id"])
            )

        return map_jira_sprint(
            sprint_data=sprint_data,
            board_id=board_id,
            issue_data=issue_data,
        )


    def fetch_sprint_issues(self, sprint_id: str, page_size: int = 100) -> List[dict]:
        """Fetch sprint issues using Jira enhanced JQL search with cursor pagination."""

        issues: List[dict] = []

        fields = [
            "summary",
            "status",
            "assignee",
            "labels",
            "created",
            "updated",
            "priority",
            "issuetype",
        ] + list(self.STORY_POINTS_FIELD_CANDIDATES)

        next_page_token = None

        while True:
            params = {
                "jql": f"sprint = {sprint_id}",
                "maxResults": page_size,
                "fields": fields,
            }

            if next_page_token:
                params["nextPageToken"] = next_page_token

            data = self._request(
                "GET",
                "/rest/api/3/search/jql",
                params=params,
            )

            batch = data.get("issues", [])

            issues.extend(
                self._normalize_issue(raw)
                for raw in batch
            )

            next_page_token = data.get("nextPageToken")

            if not next_page_token or not batch:
                break

        return issues


    def fetch_issue_history(self, issue_key: str) -> List[dict]:
        """GET /rest/api/3/issue/{issueKey}/changelog — status transition history."""
        histories: List[dict] = []
        start_at = 0
        page_size = 100

        while True:
            data = self._request(
                "GET",
                f"/rest/api/3/issue/{issue_key}/changelog",
                params={"startAt": start_at, "maxResults": page_size},
            )
            batch = data.get("values", [])
            histories.extend(batch)

            total = data.get("total", len(histories))
            start_at += len(batch)
            if start_at >= total or not batch:
                break

        return histories
    def fetch_issue_comments(
        self,
        issue_key: str,
        page_size: int = 100,
    ) -> List[dict]:
        """Fetch all comments for a Jira issue using pagination."""

        comments: List[dict] = []
        start_at = 0

        while True:
            data = self._request(
                "GET",
                f"/rest/api/3/issue/{issue_key}/comment",
                params={
                    "startAt": start_at,
                    "maxResults": page_size,
                },
            )

            batch = data.get("comments", [])
            comments.extend(batch)

            total = data.get("total", len(comments))
            start_at += len(batch)

            if start_at >= total or not batch:
                break

        return comments

    def fetch_team_capacity(self, sprint_id: str) -> Dict[str, TeamMember]:
        """Derive per-assignee load from the sprint's current issues."""
        capacity: Dict[str, TeamMember] = {}
        for issue in self.fetch_sprint_issues(sprint_id):
            assignee = issue.get("assignee") or "Unassigned"
            account_id = issue.get("assignee_account_id") or assignee
            member = capacity.setdefault(
                account_id, TeamMember(account_id=account_id, display_name=assignee)
            )
            member.assigned_points += issue.get("story_points") or 0
            member.assigned_issue_count += 1
        return capacity


    def fetch_all_boards(
        self,
        board_ids: List[str],
        max_workers: int = 5,
        include_issues: bool = True,
    ):
        """Fetch active sprints from multiple boards in parallel."""

        results = {}

        if not board_ids:
            return results

        workers = max(1, min(max_workers, len(board_ids)))

        with ThreadPoolExecutor(max_workers=workers) as executor:
            futures = {
                executor.submit(
                    self._fetch_board_worker,
                    board_id,
                    include_issues,
                ): board_id
                for board_id in board_ids
            }

            for future in as_completed(futures):
                board_id = futures[future]

                try:
                    results[board_id] = future.result()
                except Exception as exc:
                    logger.error(
                        "Failed to fetch board %s: %s",
                        board_id,
                        exc.__class__.__name__,
                    )
                    results[board_id] = None

        return results


    # -- helpers ----------------------------------------------------------- #

    def _normalize_issue(self, raw_issue: dict) -> dict:
        fields = raw_issue.get("fields", {}) or {}

        story_points = None
        candidate_fields = (
            [self.story_points_field] if self.story_points_field else self.STORY_POINTS_FIELD_CANDIDATES
        )
        for field_name in candidate_fields:
            value = fields.get(field_name)
            if value is not None:
                story_points = value
                break

        assignee_obj = fields.get("assignee") or {}
        status_obj = fields.get("status") or {}
        priority_obj = fields.get("priority") or {}
        issuetype_obj = fields.get("issuetype") or {}

        return {
            "key": raw_issue.get("key"),
            "summary": fields.get("summary", ""),
            "status": status_obj.get("name", "Unknown"),
            "assignee": assignee_obj.get("displayName", "Unassigned"),
            "assignee_account_id": assignee_obj.get("accountId"),
            "story_points": story_points or 0,
            "labels": fields.get("labels", []) or [],
            "created": fields.get("created"),
            "updated": fields.get("updated"),
            "priority": priority_obj.get("name", "None"),
            "issue_type": issuetype_obj.get("name", "Unknown"),
        }


class _RateLimitedTransient(Exception):
    """Internal signal indicating Jira returned HTTP 429."""

    def __init__(self, retry_after: float = 1.0):
        self.retry_after = retry_after
        super().__init__("Jira rate limit exceeded")

class _ServerErrorTransient(Exception):
    def __init__(self, status_code: int):
        self.status_code = status_code
        super().__init__(f"Jira server error {status_code}")
