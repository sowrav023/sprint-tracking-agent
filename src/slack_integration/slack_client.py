"""Slack API client for posting messages."""

from __future__ import annotations

import time
from typing import Any, Dict, List, Optional

import requests

from datetime import datetime, UTC
from src.logger import get_logger
from src.slack_integration.message_queue import MessageQueue

logger = get_logger(__name__)


class SlackAPIError(Exception):
    """Base Slack API exception."""


class SlackAuthError(SlackAPIError):
    """Raised when Slack authentication fails."""


class SlackRateLimitError(SlackAPIError):
    """Raised when Slack rate limit is hit."""

    def __init__(
        self,
        message: str = "Rate limited",
        retry_after: int = 1,
    ):
        super().__init__(
            f"{message}, retry after {retry_after}s"
        )

        self.retry_after = retry_after


class SlackClient:
    """Slack API client."""

    BASE_URL = "https://slack.com/api"

    DEFAULT_TIMEOUT = 30

    MAX_RETRIES = 2

    INITIAL_DELAY = 1

    MAX_DELAY = 4

    def __init__(
        self,
        token: str,
        timeout: int = DEFAULT_TIMEOUT,
    ):
        """Initialize Slack client."""

        if (
            not isinstance(token, str)
            or not token.strip()
        ):
            raise ValueError(
                "Slack token must be a non-empty string"
            )

        self.token = token.strip()

        self.timeout = timeout

        self.message_queue = MessageQueue()

        self.on_call_members: List[str] = []

        self.headers = {
            "Authorization": (
                f"Bearer {self.token}"
            ),
            "Content-Type": (
                "application/json; charset=utf-8"
            ),
        }

        logger.info(
            "Initialized Slack client"
        )

    def set_on_call_members(
        self,
        members: List[str],
    ) -> None:
        """Set on-call Slack user IDs."""

        self.on_call_members = (
            members or []
        )

    def _normalize_success(
        self,
        data: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Normalize successful responses."""

        normalized = dict(data)

        normalized["success"] = True

        return normalized

    def _handle_response(
        self,
        response: requests.Response,
        endpoint: str,
    ) -> Dict[str, Any]:
        """Handle Slack API response."""

        # Rate limiting
        if response.status_code == 429:

            retry_after = int(
                response.headers.get(
                    "Retry-After",
                    1,
                )
            )

            raise SlackRateLimitError(
                "Rate limited",
                retry_after,
            )

        # Auth failures
        if response.status_code in (
            401,
            403,
        ):
            raise SlackAuthError(
                "invalid_auth"
            )

        # Parse JSON
        try:

            data = response.json()

        except Exception as exc:

            raise SlackAPIError(
                f"Invalid JSON response: {exc}"
            ) from exc

        # HTTP failures
        if response.status_code >= 400:

            raise SlackAPIError(
                data.get(
                    "error",
                    f"HTTP {response.status_code}",
                )
            )

        # Slack logical errors
        if not data.get("ok", False):

            error = data.get(
                "error",
                "unknown_error",
            )

            if error in (
                "invalid_auth",
                "not_authed",
                "account_inactive",
            ):
                raise SlackAuthError(error)

            raise SlackAPIError(error)

        return self._normalize_success(
            data
        )

    def _request(
        self,
        endpoint: str,
        payload: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Make Slack API POST request."""

        try:

            response = requests.post(
                f"{self.BASE_URL}/{endpoint}",
                headers=self.headers,
                json=payload,
                timeout=self.timeout,
            )

            return self._handle_response(
                response=response,
                endpoint=endpoint,
            )

        except requests.RequestException as exc:

            message = str(exc).replace(
                self.token,
                "[REDACTED]",
            )

            raise SlackAPIError(
                message
            ) from exc

    def _post_message_internal(
        self,
        channel: str,
        text: str = "",
        blocks: Optional[
            List[Dict[str, Any]]
        ] = None,
        thread_ts: Optional[str] = None,
        reply_broadcast: bool = False,
    ) -> Dict[str, Any]:
        """Low-level post message."""

        payload: Dict[str, Any] = {
            "channel": channel,
            "text": text or "",
        }

        if blocks:
            payload["blocks"] = blocks

        if thread_ts:
            payload["thread_ts"] = thread_ts

        if reply_broadcast:
            payload[
                "reply_broadcast"
            ] = reply_broadcast

        return self._request(
            "chat.postMessage",
            payload,
        )

    def post_message(
        self,
        channel: str,
        text: str = "",
        blocks: Optional[
            List[Dict[str, Any]]
        ] = None,
        thread_ts: Optional[str] = None,
        reply_broadcast: bool = False,
    ) -> Dict[str, Any]:
        """Post message to Slack."""

        delay = self.INITIAL_DELAY

        last_error: Optional[
            Exception
        ] = None

        for attempt in range(
            self.MAX_RETRIES + 1
        ):

            try:

                return self._post_message_internal(
                    channel=channel,
                    text=text,
                    blocks=blocks,
                    thread_ts=thread_ts,
                    reply_broadcast=reply_broadcast,
                )

            except SlackRateLimitError:

                raise

            except SlackAPIError as exc:

                last_error = exc

                if (
                    attempt
                    >= self.MAX_RETRIES
                ):
                    raise

                logger.warning(
                    "Retrying Slack request",
                    attempt=attempt + 1,
                )

                time.sleep(delay)

                delay = min(
                    delay * 2,
                    self.MAX_DELAY,
                )

        raise (
            last_error
            or SlackAPIError(
                "Unknown Slack error"
            )
        )

    def update_message(
        self,
        channel: str,
        ts: str,
        text: str = "",
        blocks: Optional[
            List[Dict[str, Any]]
        ] = None,
    ) -> Dict[str, Any]:
        """Update Slack message."""

        payload: Dict[str, Any] = {
            "channel": channel,
            "ts": ts,
            "text": text or "",
        }

        if blocks:
            payload["blocks"] = blocks

        return self._request(
            "chat.update",
            payload,
        )

    def get_channel_info(
        self,
        channel: str,
    ) -> Dict[str, Any]:
        """Get Slack channel info."""

        try:

            response = requests.get(
                f"{self.BASE_URL}/conversations.info",
                headers=self.headers,
                params={
                    "channel": channel,
                },
                timeout=self.timeout,
            )

        except requests.RequestException as exc:

            message = str(exc).replace(
                self.token,
                "[REDACTED]",
            )

            raise SlackAPIError(
                message
            ) from exc

        if response.status_code == 429:

            retry_after = int(
                response.headers.get(
                    "Retry-After",
                    1,
                )
            )

            raise SlackRateLimitError(
                "Rate limited",
                retry_after,
            )

        if response.status_code in (
            401,
            403,
        ):
            raise SlackAuthError(
                "invalid_auth"
            )

        try:

            data = response.json()

        except Exception as exc:

            raise SlackAPIError(
                f"Invalid JSON response: {exc}"
            ) from exc

        if not data.get("ok", False):

            error = data.get(
                "error",
                "unknown_error",
            )

            if error in (
                "invalid_auth",
                "not_authed",
                "account_inactive",
            ):
                raise SlackAuthError(error)

            raise SlackAPIError(error)

        channel_data = data.get(
            "channel",
            {},
        )

        return {
            "success": True,
            "channel_id": channel_data.get(
                "id"
            ),
            "channel_name": channel_data.get(
                "name"
            ),
            "is_private": channel_data.get(
                "is_private",
                False,
            ),
            "is_archived": channel_data.get(
                "is_archived",
                False,
            ),
            "raw": channel_data,
        }

    def validate_token(
        self,
    ) -> bool:
        """Validate Slack token."""

        try:

            response = requests.get(
                f"{self.BASE_URL}/auth.test",
                headers=self.headers,
                timeout=self.timeout,
            )

            if response.status_code in (
                401,
                403,
            ):
                return False

            data = response.json()

            return bool(
                data.get("ok", False)
            )

        except Exception:
            return False

    def queue_message(
        self,
        channel: str,
        text: str,
        blocks: Optional[
            List[Dict[str, Any]]
        ] = None,
        priority: int = 5,
        thread_ts: Optional[str] = None,
        reply_broadcast: bool = False,
    ) -> bool:
        """Queue message."""

        self.message_queue.enqueue(
            channel=channel,
            text=text,
            blocks=blocks or [],
            priority=priority,
            thread_ts=thread_ts,
            reply_broadcast=reply_broadcast,
        )

        return True

    def process_message_queue(
        self,
    ) -> Dict[str, int]:
        """Process queued messages."""

        successful = 0

        failed = 0

        while True:

            message = (
                self.message_queue.dequeue()
            )

            if not message:
                break

            try:

                self.post_message(
                    channel=message.get(
                        "channel",
                        "",
                    ),
                    text=message.get(
                        "text",
                        "",
                    ),
                    blocks=message.get(
                        "blocks",
                    ),
                    thread_ts=message.get(
                        "thread_ts",
                    ),
                    reply_broadcast=message.get(
                        "reply_broadcast",
                        False,
                    ),
                )

                successful += 1

            except SlackRateLimitError:

                failed += 1

                return {
                    "successful_count": successful,
                    "failed_count": failed,
                }

            except SlackAPIError:

                failed += 1

                logger.exception(
                    "Failed queued message"
                )

        return {
            "successful_count": successful,
            "failed_count": failed,
        }