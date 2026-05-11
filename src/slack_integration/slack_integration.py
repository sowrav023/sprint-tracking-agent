"""Slack integration orchestrator."""

from datetime import datetime, timedelta
from typing import Dict, List, Optional

from src.logger import get_logger
from src.models import Alert, DailySummary, Retrospective
from src.slack_integration.message_poster import MessagePoster
from src.slack_integration.message_queue import MessageQueue
from src.slack_integration.message_sanitizer import MessageSanitizer
from src.slack_integration.slack_client import SlackClient

logger = get_logger(__name__)


class SlackIntegration:
    """Orchestrates Slack integration with message posting, queuing, and rate limiting."""

    def __init__(
        self,
        slack_token: str,
        persistence_dir: Optional[str] = None,
        on_call_members: Optional[List[str]] = None,
    ):
        self.slack_client = SlackClient(slack_token)
        self.message_queue = MessageQueue(persistence_dir=persistence_dir)

        self.slack_client.message_queue = self.message_queue
        self.message_poster = MessagePoster(self.slack_client)
        self.message_sanitizer = MessageSanitizer()

        if on_call_members:
            self.slack_client.set_on_call_members(on_call_members)

        self.rate_limit_until: Optional[datetime] = None
        self.last_rate_limit_check = datetime.utcnow()

        logger.info("Initialized Slack integration")

    def post_daily_standup(self, channel: str, summary: DailySummary, sanitize: bool = True) -> Dict:
        """Post daily standup report to Slack."""
        try:
            if self._is_rate_limited():
                self._queue_daily_standup(channel, summary)
                return {"success": False, "queued": True, "rate_limited": True}

            return self.message_poster.post_daily_standup(channel=channel, summary=summary)

        except Exception as e:
            logger.error("Failed to post daily standup", error=str(e))
            return {"success": False, "error": str(e), "queued": False}

    def post_alert(
        self,
        channel: str,
        alert: Alert,
        mention_on_call: bool = False,
        sanitize: bool = True,
    ) -> Dict:
        """Post alert to Slack."""
        try:
            if self._is_rate_limited():
                self._queue_alert(channel, alert)
                return {"success": False, "queued": True, "rate_limited": True}

            return self.message_poster.post_alert(
                channel=channel,
                alert=alert,
                mention_on_call=mention_on_call,
            )

        except Exception as e:
            logger.error("Failed to post alert", error=str(e))
            return {"success": False, "error": str(e), "queued": False}

    def post_alert_batch(self, channel: str, alerts: List[Alert], sanitize: bool = True) -> Dict:
        """Post batch of alerts to Slack."""
        try:
            if not alerts:
                return {"success": False, "error": "No alerts to post", "queued": False}

            if self._is_rate_limited():
                self._queue_alert_batch(channel, alerts)
                return {"success": False, "queued": True, "rate_limited": True}

            return self.message_poster.post_alert_batch(channel=channel, alerts=alerts)

        except Exception as e:
            logger.error("Failed to post alert batch", error=str(e))
            return {"success": False, "error": str(e), "queued": False}

    def post_retrospective(self, channel: str, retrospective: Retrospective, sanitize: bool = True) -> Dict:
        """Post retrospective report to Slack."""
        try:
            if self._is_rate_limited():
                self._queue_retrospective(channel, retrospective)
                return {"success": False, "queued": True, "rate_limited": True}

            return self.message_poster.post_retrospective(channel=channel, retrospective=retrospective)

        except Exception as e:
            logger.error("Failed to post retrospective", error=str(e))
            return {"success": False, "error": str(e), "queued": False}

    def process_queued_messages(self) -> Dict:
        """Process queued messages."""
        try:
            if self._is_rate_limited():
                return {
                    "success": False,
                    "error": "Still rate limited",
                    "queue_size": self.message_queue.size(),
                }

            return self.message_poster.process_queued_messages()

        except Exception as e:
            logger.error("Failed to process queued messages", error=str(e))
            return {"success": False, "error": str(e), "queue_size": self.message_queue.size()}

    def get_queue_status(self) -> Dict:
        """Get current queue status."""
        return {
            "queue_size": self.message_queue.size(),
            "is_empty": self.message_queue.is_empty(),
            "is_rate_limited": self._is_rate_limited(),
            "rate_limit_until": self.rate_limit_until.isoformat() if self.rate_limit_until else None,
            "statistics": self.message_queue.get_statistics(),
        }

    def set_on_call_members(self, user_ids: List[str]) -> None:
        self.slack_client.set_on_call_members(user_ids)
        logger.info("On-call members updated", count=len(user_ids))

    def validate_token(self) -> bool:
        return self.slack_client.validate_token()

    def _is_rate_limited(self) -> bool:
        if not self.rate_limit_until:
            return False
        if datetime.utcnow() < self.rate_limit_until:
            return True
        self.rate_limit_until = None
        return False

    def _set_rate_limit(self, seconds: int = 60) -> None:
        self.rate_limit_until = datetime.utcnow() + timedelta(seconds=seconds)
        logger.warning("Rate limit set", retry_at=self.rate_limit_until)

    def _queue_daily_standup(self, channel: str, summary: DailySummary) -> None:
        from src.reporting.slack_formatter import SlackFormatter

        formatted = SlackFormatter.format_daily_standup(summary)
        self.message_queue.enqueue(
            channel=channel,
            blocks=formatted.get("blocks"),
            text=formatted.get("text", "Daily Standup"),
            priority=5,
        )

    def _queue_alert(self, channel: str, alert: Alert) -> None:
        from src.reporting.slack_formatter import SlackFormatter

        formatted = SlackFormatter.format_alert(alert)
        self.message_queue.enqueue(
            channel=channel,
            blocks=formatted.get("blocks"),
            text=formatted.get("text", f"Alert: {alert.message}"),
            priority=10,
        )

    def _queue_alert_batch(self, channel: str, alerts: List[Alert]) -> None:
        from src.reporting.slack_formatter import SlackFormatter

        formatted = SlackFormatter.format_alert_batch(alerts)
        self.message_queue.enqueue(
            channel=channel,
            blocks=formatted.get("blocks"),
            text=formatted.get("text", f"{len(alerts)} Alert(s)"),
            priority=10,
        )

    def _queue_retrospective(self, channel: str, retrospective: Retrospective) -> None:
        from src.reporting.slack_formatter import SlackFormatter

        formatted = SlackFormatter.format_retrospective(retrospective)
        self.message_queue.enqueue(
            channel=channel,
            blocks=formatted.get("blocks"),
            text=formatted.get("text", "Retrospective"),
            priority=5,
        )
