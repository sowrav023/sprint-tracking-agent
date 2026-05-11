"""Jira API client for fetching sprint and issue data."""

from concurrent.futures import (
    ThreadPoolExecutor,
    as_completed,
)
from datetime import datetime
from typing import Any, Dict, List, Optional

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from src.logger import get_logger
from src.models import (
    Issue,
    IssuePriority,
    IssueStatus,
    IssueType,
    Sprint,
    SprintState,
)
from src.utils.retry import retry_with_backoff

logger = get_logger(__name__)


class JiraClient:
    """Jira API client for fetching sprint and issue data."""

    SPRINT_ENDPOINT = (
        "/rest/api/3/board/{board_id}/sprint"
    )

    SEARCH_ENDPOINT = (
        "/rest/api/3/search"
    )

    ISSUE_ENDPOINT = (
        "/rest/api/3/issue/{issue_key}"
    )

    STORY_POINTS_FIELDS = [
        "customfield_10000",
        "customfield_10016",
        "customfield_10026",
    ]

    def __init__(
        self,
        url: str,
        token: str,
        timeout: int = 30,
        max_retries: int = 3,
        backoff_factor: float = 2.0,
    ):
        self.url = url.rstrip("/")
        self.token = token
        self.timeout = timeout
        self.max_retries = max_retries
        self.backoff_factor = (
            backoff_factor
        )

        self.session = (
            self._create_session()
        )

    def _create_session(
        self,
    ) -> requests.Session:
        """Create configured requests session."""

        session = requests.Session()

        retry_strategy = Retry(
            total=self.max_retries,
            backoff_factor=(
                self.backoff_factor
            ),
            status_forcelist=[
                429,
                500,
                502,
                503,
                504,
            ],
            allowed_methods=[
                "GET",
                "POST",
            ],
        )

        adapter = HTTPAdapter(
            max_retries=retry_strategy
        )

        session.mount(
            "http://",
            adapter,
        )

        session.mount(
            "https://",
            adapter,
        )

        return session

    def _get_headers(
        self,
    ) -> Dict[str, str]:
        """Return Jira headers."""

        return {
            "Authorization": (
                f"Bearer {self.token}"
            ),
            "Content-Type": (
                "application/json"
            ),
            "Accept": (
                "application/json"
            ),
        }

    def _make_request(
        self,
        method: str,
        endpoint: str,
        params: Optional[
            Dict[str, Any]
        ] = None,
        json_data: Optional[
            Dict[str, Any]
        ] = None,
    ) -> Dict[str, Any]:
        """Execute Jira API request."""

        url = f"{self.url}{endpoint}"

        response = self.session.request(
            method=method,
            url=url,
            headers=self._get_headers(),
            params=params,
            json=json_data,
            timeout=self.timeout,
        )

        if response.status_code == 401:
            raise requests.exceptions.HTTPError(
                (
                    "Unauthorized - "
                    "check your Jira token"
                )
            )

        if response.status_code == 429:
            raise requests.exceptions.HTTPError(
                "Rate limit exceeded"
            )

        response.raise_for_status()

        return response.json()

    def fetch_active_sprint(
        self,
        board_id: str,
        include_issues: bool = False,
    ) -> Optional[Sprint]:
        """
        Fetch active sprint.

        NOTE:
        include_issues defaults to False
        to preserve backward compatibility
        with existing tests/mocks.
        """

        def _fetch():
            response = (
                self._make_request(
                    "GET",
                    self.SPRINT_ENDPOINT.format(
                        board_id=board_id,
                    ),
                    params={
                        "state": "ACTIVE",
                    },
                )
            )

            sprints = response.get(
                "values",
                [],
            )

            if not sprints:
                return None

            sprint = self._parse_sprint(
                sprints[0],
                board_id,
            )

            # Optional issue loading
            # avoids breaking older tests
            if include_issues:
                try:
                    sprint.issues = (
                        self.fetch_sprint_issues(
                            sprint.id,
                            board_id,
                        )
                    )

                except Exception as e:
                    logger.warning(
                        (
                            "Failed to load "
                            "sprint issues"
                        ),
                        sprint_id=sprint.id,
                        error=str(e),
                    )

            return sprint

        return retry_with_backoff(
            _fetch,
            max_retries=(
                self.max_retries
            ),
            backoff_factor=(
                self.backoff_factor
            ),
            initial_delay=1.0,
            exceptions=(
                requests.exceptions.RequestException,
            ),
        )

    def fetch_sprint_issues(
        self,
        sprint_id: str,
        board_id: Optional[
            str
        ] = None,
    ) -> List[Issue]:
        """Fetch sprint issues."""

        def _fetch():
            jql = (
                f"sprint = {sprint_id} "
                "AND type != Sub-task"
            )

            all_issues = []

            start_at = 0
            max_results = 50

            while True:
                response = (
                    self._make_request(
                        "GET",
                        self.SEARCH_ENDPOINT,
                        params={
                            "jql": jql,
                            "startAt": start_at,
                            "maxResults": (
                                max_results
                            ),
                            "expand": (
                                "changelog"
                            ),
                            "fields": (
                                "key,"
                                "summary,"
                                "status,"
                                "assignee,"
                                "labels,"
                                "issuetype,"
                                "priority,"
                                "created,"
                                "updated,"
                                "customfield_10000,"
                                "customfield_10016,"
                                "customfield_10026"
                            ),
                        },
                    )
                )

                issues = response.get(
                    "issues",
                    [],
                )

                if not issues:
                    break

                for issue_data in issues:
                    try:
                        parsed_issue = (
                            self._parse_issue(
                                issue_data
                            )
                        )

                        all_issues.append(
                            parsed_issue
                        )

                    except Exception as e:
                        logger.warning(
                            (
                                "Failed to "
                                "parse issue"
                            ),
                            issue_key=(
                                issue_data.get(
                                    "key"
                                )
                            ),
                            error=str(e),
                        )

                if (
                    len(issues)
                    < max_results
                ):
                    break

                start_at += max_results

            return all_issues

        return retry_with_backoff(
            _fetch,
            max_retries=(
                self.max_retries
            ),
            backoff_factor=(
                self.backoff_factor
            ),
            initial_delay=1.0,
            exceptions=(
                requests.exceptions.RequestException,
            ),
        )

    def fetch_issue_history(
        self,
        issue_key: str,
    ) -> List[Dict[str, Any]]:
        """Fetch issue status history."""

        def _fetch():
            response = (
                self._make_request(
                    "GET",
                    self.ISSUE_ENDPOINT.format(
                        issue_key=issue_key,
                    ),
                    params={
                        "expand": (
                            "changelog"
                        )
                    },
                )
            )

            status_changes = []

            for history in response.get(
                "changelog",
                {},
            ).get("histories", []):
                for item in history.get(
                    "items",
                    [],
                ):
                    if (
                        item.get("field")
                        == "status"
                    ):
                        status_changes.append(
                            {
                                "timestamp": (
                                    history.get(
                                        "created"
                                    )
                                ),
                                "from_status": (
                                    item.get(
                                        "fromString"
                                    )
                                ),
                                "to_status": (
                                    item.get(
                                        "toString"
                                    )
                                ),
                            }
                        )

            return status_changes

        return retry_with_backoff(
            _fetch,
            max_retries=(
                self.max_retries
            ),
            backoff_factor=(
                self.backoff_factor
            ),
            initial_delay=1.0,
            exceptions=(
                requests.exceptions.RequestException,
            ),
        )

    def fetch_all_boards(
        self,
        board_ids: List[str],
        max_workers: int = 5,
        include_issues: bool = False,
    ) -> Dict[str, Optional[Sprint]]:
        """Fetch active sprint for all boards."""

        results = {}

        with ThreadPoolExecutor(
            max_workers=max_workers,
        ) as executor:

            futures = {
                executor.submit(
                    self.fetch_active_sprint,
                    board_id,
                    include_issues,
                ): board_id
                for board_id in board_ids
            }

            for future in as_completed(
                futures
            ):
                board_id = futures[
                    future
                ]

                try:
                    results[
                        board_id
                    ] = future.result()

                except Exception as e:
                    logger.error(
                        (
                            "Failed to fetch "
                            "board sprint"
                        ),
                        board_id=board_id,
                        error=str(e),
                    )

                    results[
                        board_id
                    ] = None

        return results

    def _parse_sprint(
        self,
        sprint_data: Dict[str, Any],
        board_id: str,
    ) -> Sprint:
        """Parse sprint payload."""

        return Sprint(
            id=str(
                sprint_data.get(
                    "id",
                    "",
                )
            ),
            name=sprint_data.get(
                "name",
                "Unknown",
            ),
            board_id=board_id,
            start_date=(
                self._parse_datetime(
                    sprint_data.get(
                        "startDate"
                    )
                )
            ),
            end_date=(
                self._parse_datetime(
                    sprint_data.get(
                        "endDate"
                    )
                )
            ),
            state=SprintState(
                sprint_data.get(
                    "state",
                    "FUTURE",
                )
            ),
            goal=sprint_data.get(
                "goal"
            ),
        )

    def _parse_issue(
        self,
        issue_data: Dict[str, Any],
    ) -> Issue:
        """Parse Jira issue."""

        fields = issue_data.get(
            "fields",
            {},
        )

        status = self._parse_status(
            fields.get(
                "status",
                {},
            ).get(
                "name",
                "To Do",
            )
        )

        assignee_data = fields.get(
            "assignee"
        )

        assignee = (
            assignee_data.get(
                "displayName"
            )
            if assignee_data
            else None
        )

        # Story points
        raw_story_points = 0

        for field_name in (
            self.STORY_POINTS_FIELDS
        ):
            value = fields.get(
                field_name
            )

            if value not in (
                None,
                "",
            ):
                raw_story_points = value
                break

        try:
            story_points = int(
                float(
                    raw_story_points
                )
            )

        except (
            TypeError,
            ValueError,
        ):
            story_points = 0

        # Issue type
        issue_type_name = (
            fields.get(
                "issuetype",
                {},
            ).get(
                "name",
                "Task",
            )
        )

        try:
            issue_type = IssueType(
                issue_type_name
            )

        except ValueError:
            issue_type = (
                IssueType.TASK
            )

        # Priority
        priority_name = (
            fields.get(
                "priority",
                {},
            ).get(
                "name",
                "Medium",
            )
        )

        try:
            priority = (
                IssuePriority(
                    priority_name
                )
            )

        except ValueError:
            priority = (
                IssuePriority.MEDIUM
            )

        created_date = (
            self._parse_datetime(
                fields.get(
                    "created"
                )
            )
        )

        updated_date = (
            self._parse_datetime(
                fields.get(
                    "updated"
                )
            )
        )

        status_changed_date = (
            updated_date
        )

        histories = (
            issue_data.get(
                "changelog",
                {},
            ).get(
                "histories",
                [],
            )
        )

        latest_change = (
            updated_date
        )

        for history in histories:
            for item in history.get(
                "items",
                [],
            ):
                if (
                    item.get("field")
                    == "status"
                ):
                    change_date = (
                        self._parse_datetime(
                            history.get(
                                "created"
                            )
                        )
                    )

                    if (
                        change_date
                        > latest_change
                    ):
                        latest_change = (
                            change_date
                        )

        status_changed_date = (
            latest_change
        )

        return Issue(
            key=issue_data.get(
                "key",
                "",
            ),
            summary=fields.get(
                "summary",
                "",
            ),
            status=status,
            assignee=assignee,
            story_points=story_points,
            issue_type=issue_type,
            priority=priority,
            labels=fields.get(
                "labels",
                [],
            ),
            created_date=(
                created_date
            ),
            updated_date=(
                updated_date
            ),
            status_changed_date=(
                status_changed_date
            ),
        )

    @staticmethod
    def _parse_status(
        status_name: str,
    ) -> IssueStatus:
        """Parse Jira issue status."""

        status_map = {
            "To Do": (
                IssueStatus.TODO
            ),
            "In Progress": (
                IssueStatus.IN_PROGRESS
            ),
            "In Review": (
                IssueStatus.IN_REVIEW
            ),
            "Code Review": (
                IssueStatus.IN_REVIEW
            ),
            "Blocked": (
                IssueStatus.BLOCKED
            ),
            "Done": (
                IssueStatus.DONE
            ),
            "Closed": (
                IssueStatus.CLOSED
            ),
            "Resolved": (
                IssueStatus.RESOLVED
            ),
        }

        if status_name in status_map:
            return status_map[
                status_name
            ]

        for (
            key,
            value,
        ) in status_map.items():
            if (
                key.lower()
                == status_name.lower()
            ):
                return value

        return IssueStatus.TODO

    @staticmethod
    def _parse_datetime(
        date_str: Optional[str],
    ) -> datetime:
        """Parse Jira datetime."""

        if not date_str:
            return datetime.utcnow()

        try:
            if "+" in date_str:
                date_str = (
                    date_str.split(
                        "+"
                    )[0]
                )

            elif "Z" in date_str:
                date_str = (
                    date_str.replace(
                        "Z",
                        "",
                    )
                )

            return datetime.fromisoformat(
                date_str
            )

        except (
            ValueError,
            AttributeError,
            TypeError,
        ):
            return datetime.utcnow()