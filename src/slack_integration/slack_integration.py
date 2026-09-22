"""Slack integration orchestrator."""

from datetime import datetime, timedelta
from typing import Dict, List, Optional

from src.logger import get_logger
from src.models import Alert, DailySummary, Retrospective
from src.slack_integration.message_poster import MessagePoster
from src.slack_integration.message_queue import MessageQueue
from src.slack_integration.message_sanitizer import MessageSanitizer
from src.slack_integration.slack_client import (
    SlackClient,
    SlackRateLimitError,
)

logger = get_logger(__name__)


class SlackIntegration:
    """
    Orchestrates Slack integration with:
    - message posting
    - queue handling
    - retry/rate-limit handling
    """

    def __init__(
        self,
        slack_token: str,
        persistence_dir: Optional[str] = None,
        on_call_members: Optional[List[str]] = None,
    ):
        """Initialize Slack integration."""

        self.slack_client = SlackClient(slack_token)

        self.message_queue = MessageQueue(
            persistence_dir=persistence_dir
        )

        # share SAME queue instance
        self.slack_client.message_queue = (
            self.message_queue
        )

        self.message_poster = MessagePoster(
            self.slack_client
        )

        self.message_sanitizer = (
            MessageSanitizer()
        )

        if on_call_members:
            self.slack_client.set_on_call_members(
                on_call_members
            )

        self.rate_limit_until: Optional[
            datetime
        ] = None

        self.last_rate_limit_check = (
            datetime.utcnow()
        )

        logger.info(
            "Initialized Slack integration"
        )

    def post_daily_standup(
        self,
        channel: str,
        summary: DailySummary,
        sanitize: bool = True,
    ) -> Dict:
        """Post daily standup report."""

        try:

            if self._is_rate_limited():

                self._queue_daily_standup(
                    channel,
                    summary,
                )

                return {
                    "success": False,
                    "queued": True,
                    "rate_limited": True,
                }

            return self.message_poster.post_daily_standup(
                channel=channel,
                summary=summary,
            )

        except SlackRateLimitError as exc:

            retry_after = getattr(
                exc,
                "retry_after",
                60,
            )

            self._set_rate_limit(
                retry_after
            )

            # DO NOT QUEUE AGAIN HERE
            # MessagePoster already queued it

            return {
                "success": False,
                "queued": True,
                "rate_limited": True,
                "retry_after": retry_after,
            }

        except Exception as exc:

            logger.error(
                "Failed to post daily standup",
                error=str(exc),
            )

            return {
                "success": False,
                "error": str(exc),
                "queued": False,
            }

    def post_alert(
        self,
        channel: str,
        alert: Alert,
        mention_on_call: bool = False,
        sanitize: bool = True,
    ) -> Dict:
        """Post alert."""

        try:

            if self._is_rate_limited():

                self._queue_alert(
                    channel,
                    alert,
                )

                return {
                    "success": False,
                    "queued": True,
                    "rate_limited": True,
                }

            return self.message_poster.post_alert(
                channel=channel,
                alert=alert,
                mention_on_call=mention_on_call,
            )

        except SlackRateLimitError as exc:

            retry_after = getattr(
                exc,
                "retry_after",
                60,
            )

            self._set_rate_limit(
                retry_after
            )

            # DO NOT QUEUE AGAIN HERE
            # MessagePoster already queued it

            return {
                "success": False,
                "queued": True,
                "rate_limited": True,
                "retry_after": retry_after,
            }

        except Exception as exc:

            logger.error(
                "Failed to post alert",
                error=str(exc),
            )

            return {
                "success": False,
                "error": str(exc),
                "queued": False,
            }

    def post_alert_batch(
        self,
        channel: str,
        alerts: List[Alert],
        sanitize: bool = True,
    ) -> Dict:
        """Post alert batch."""

        try:

            if not alerts:
                return {
                    "success": False,
                    "error": "No alerts to post",
                    "queued": False,
                }

            if self._is_rate_limited():

                self._queue_alert_batch(
                    channel,
                    alerts,
                )

                return {
                    "success": False,
                    "queued": True,
                    "rate_limited": True,
                }

            return self.message_poster.post_alert_batch(
                channel=channel,
                alerts=alerts,
            )

        except SlackRateLimitError as exc:

            retry_after = getattr(
                exc,
                "retry_after",
                60,
            )

            self._set_rate_limit(
                retry_after
            )

            return {
                "success": False,
                "queued": True,
                "rate_limited": True,
                "retry_after": retry_after,
            }

        except Exception as exc:

            logger.error(
                "Failed to post alert batch",
                error=str(exc),
            )

            return {
                "success": False,
                "error": str(exc),
                "queued": False,
            }

    def post_retrospective(
        self,
        channel: str,
        retrospective: Retrospective,
        sanitize: bool = True,
    ) -> Dict:
        """Post retrospective."""

        try:

            if self._is_rate_limited():

                self._queue_retrospective(
                    channel,
                    retrospective,
                )

                return {
                    "success": False,
                    "queued": True,
                    "rate_limited": True,
                }

            return self.message_poster.post_retrospective(
                channel=channel,
                retrospective=retrospective,
            )

        except SlackRateLimitError as exc:

            retry_after = getattr(
                exc,
                "retry_after",
                60,
            )

            self._set_rate_limit(
                retry_after
            )

            return {
                "success": False,
                "queued": True,
                "rate_limited": True,
                "retry_after": retry_after,
            }

        except Exception as exc:

            logger.error(
                "Failed to post retrospective",
                error=str(exc),
            )

            return {
                "success": False,
                "error": str(exc),
                "queued": False,
            }

    def process_queued_messages(
        self,
    ) -> Dict:
        """Process queued messages."""

        try:

            if self._is_rate_limited():

                return {
                    "success": False,
                    "error": "Still rate limited",
                    "queue_size": self.message_queue.size(),
                }

            return self.message_poster.process_queued_messages()

        except Exception as exc:

            logger.error(
                "Failed to process queued messages",
                error=str(exc),
            )

            return {
                "success": False,
                "error": str(exc),
                "queue_size": self.message_queue.size(),
            }

    def get_queue_status(
        self,
    ) -> Dict:
        """Get queue status."""

        return {
            "queue_size": self.message_queue.size(),
            "is_empty": self.message_queue.is_empty(),
            "is_rate_limited": self._is_rate_limited(),
            "rate_limit_until": (
                self.rate_limit_until.isoformat()
                if self.rate_limit_until
                else None
            ),
            "statistics": self.message_queue.get_statistics(),
        }

    def set_on_call_members(
        self,
        user_ids: List[str],
    ) -> None:
        """Set on-call members."""

        self.slack_client.set_on_call_members(
            user_ids
        )

        logger.info(
            "On-call members updated",
            count=len(user_ids),
        )

    def validate_token(
        self,
    ) -> bool:
        """Validate Slack token."""

        return self.slack_client.validate_token()

    def _is_rate_limited(
        self,
    ) -> bool:
        """Check if currently rate limited."""

        if not self.rate_limit_until:
            return False

        if datetime.utcnow() < self.rate_limit_until:
            return True

        self.rate_limit_until = None

        return False

    def _set_rate_limit(
        self,
        seconds: int = 60,
    ) -> None:
        """Set rate limit timer."""

        self.rate_limit_until = (
            datetime.utcnow()
            + timedelta(seconds=seconds)
        )

        logger.warning(
            "Rate limit set",
            retry_at=self.rate_limit_until,
        )

    def _queue_daily_standup(
        self,
        channel: str,
        summary: DailySummary,
    ) -> None:
        """Queue daily standup."""

        from src.reporting.slack_formatter import (
            SlackFormatter,
        )

        formatted = (
            SlackFormatter.format_daily_standup(
                summary
            )
        )

        self.message_queue.enqueue(
            channel=channel,
            blocks=formatted.get(
                "blocks"
            ),
            text=formatted.get(
                "text",
                "Daily Standup",
            ),
            priority=5,
        )

    def _queue_alert(
        self,
        channel: str,
        alert: Alert,
    ) -> None:
        """Queue alert."""

        from src.reporting.slack_formatter import (
            SlackFormatter,
        )

        formatted = (
            SlackFormatter.format_alert(
                alert
            )
        )

        self.message_queue.enqueue(
            channel=channel,
            blocks=formatted.get(
                "blocks"
            ),
            text=formatted.get(
                "text",
                f"Alert: {alert.message}",
            ),
            priority=10,
        )

    def _queue_alert_batch(
        self,
        channel: str,
        alerts: List[Alert],
    ) -> None:
        """Queue alert batch."""

        from src.reporting.slack_formatter import (
            SlackFormatter,
        )

        formatted = (
            SlackFormatter.format_alert_batch(
                alerts
            )
        )

        self.message_queue.enqueue(
            channel=channel,
            blocks=formatted.get(
                "blocks"
            ),
            text=formatted.get(
                "text",
                f"{len(alerts)} Alert(s)",
            ),
            priority=10,
        )

    def _queue_retrospective(
        self,
        channel: str,
        retrospective: Retrospective,
    ) -> None:
        """Queue retrospective."""

        from src.reporting.slack_formatter import (
            SlackFormatter,
        )

        formatted = (
            SlackFormatter.format_retrospective(
                retrospective
            )
        )

        self.message_queue.enqueue(
            channel=channel,
            blocks=formatted.get(
                "blocks"
            ),
            text=formatted.get(
                "text",
                "Retrospective",
            ),
            priority=5,
        )