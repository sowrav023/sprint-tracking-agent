
"""High-level notification service for Microsoft Teams."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from src.logger import get_logger
from src.models import Alert, DailySummary, Retrospective, Sprint, SprintHealth
from src.teams_integration.teams_client import TeamsClient
from src.teams_integration.teams_message_builder import TeamsMessageBuilder
from src.teams_integration.teams_message_queue import TeamsMessageQueue

logger = get_logger(__name__)


class TeamsNotificationService:
    """Coordinate Teams card generation, queuing and delivery."""

    PRIORITY_LOW = 3
    PRIORITY_NORMAL = 5
    PRIORITY_HIGH = 8
    PRIORITY_CRITICAL = 10

    def __init__(
        self,
        teams_client: TeamsClient,
        message_queue: Optional[TeamsMessageQueue] = None,
        max_retries: int = 3,
    ):
        if max_retries < 1:
            raise ValueError("max_retries must be at least 1")

        self.teams_client = teams_client
        self.message_queue = (
    message_queue
    if message_queue is not None
    else TeamsMessageQueue()
        )
        self.max_retries = max_retries

    def _enqueue_card(
        self,
        card: Dict[str, Any],
        message_type: str,
        priority: int,
    ) -> str:
        """Persist a card before attempting delivery."""

        return self.message_queue.enqueue(
            payload=card,
            message_type=message_type,
            priority=priority,
            max_retries=self.max_retries,
        )

    def post_alert(self, alert: Alert) -> Dict[str, Any]:
        """Queue and attempt delivery of an individual alert."""

        card = TeamsMessageBuilder.build_alert_card(alert)

        priority_map = {
            "Critical": self.PRIORITY_CRITICAL,
            "High": self.PRIORITY_HIGH,
            "Medium": self.PRIORITY_NORMAL,
            "Low": self.PRIORITY_LOW,
        }

        message_id = self._enqueue_card(
            card=card,
            message_type="alert",
            priority=priority_map.get(
                str(alert.severity.value),
                self.PRIORITY_NORMAL,
            ),
        )

        result = self.process_queue(message_id=message_id)
        result["message_id"] = message_id
        return result

    def post_alert_batch(
        self,
        alerts: List[Alert],
    ) -> Dict[str, Any]:
        """Queue and attempt delivery of an alert batch."""

        if not alerts:
            return {
                "success": False,
                "error": "No alerts to post",
            }

        card = TeamsMessageBuilder.build_alert_batch_card(alerts)

        message_id = self._enqueue_card(
            card=card,
            message_type="alert_batch",
            priority=self.PRIORITY_HIGH,
        )

        result = self.process_queue(message_id=message_id)
        result["message_id"] = message_id
        return result

    def post_sprint_health(
        self,
        sprint: Sprint,
        health: SprintHealth,
        alerts: Optional[List[Alert]] = None,
    ) -> Dict[str, Any]:
        """Queue and attempt delivery of sprint health."""

        card = TeamsMessageBuilder.build_sprint_health_card(
            sprint,
            health,
            alerts,
        )

        message_id = self._enqueue_card(
            card=card,
            message_type="sprint_health",
            priority=self.PRIORITY_NORMAL,
        )

        result = self.process_queue(message_id=message_id)
        result["message_id"] = message_id
        return result

    def post_daily_standup(
        self,
        summary: DailySummary,
    ) -> Dict[str, Any]:
        """Queue and attempt delivery of daily standup."""

        card = TeamsMessageBuilder.build_daily_standup_card(summary)

        message_id = self._enqueue_card(
            card=card,
            message_type="daily_standup",
            priority=self.PRIORITY_NORMAL,
        )

        result = self.process_queue(message_id=message_id)
        result["message_id"] = message_id
        return result

    def post_retrospective(
        self,
        retrospective: Retrospective,
    ) -> Dict[str, Any]:
        """Queue and attempt delivery of retrospective."""

        card = TeamsMessageBuilder.build_retrospective_card(
            retrospective
        )

        message_id = self._enqueue_card(
            card=card,
            message_type="retrospective",
            priority=self.PRIORITY_NORMAL,
        )

        result = self.process_queue(message_id=message_id)
        result["message_id"] = message_id
        return result

    def process_queue(
        self,
        message_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Attempt delivery of queued messages.

        Failed messages remain queued until their retry limit
        is reached. Permanently failed messages are retained.
        """

        successful = 0
        failed = 0
        attempted = 0

        if message_id:
            messages = [
                self.message_queue.get_message(message_id)
            ]
            messages = [m for m in messages if m]
        else:
            messages = self.message_queue.get_all_messages()

        for message in messages:
            if message.get("status") != "queued":
                continue

            attempted += 1

            try:
                self.teams_client.send_adaptive_card(
                    message["payload"]
                )

                self.message_queue.mark_delivered(
                    message["message_id"]
                )

                successful += 1

                logger.info(
                    "Teams notification accepted by webhook",
                    message_id=message["message_id"],
                    message_type=message["message_type"],
                )

            except Exception as exc:
                self.message_queue.mark_failed(
                    message["message_id"],
                    type(exc).__name__,
                )

                failed += 1

                logger.error(
                    "Teams notification delivery failed",
                    message_id=message["message_id"],
                    message_type=message["message_type"],
                    error_type=type(exc).__name__,
                )

        statistics = self.message_queue.get_statistics()

        return {
            "success": failed == 0,
            "attempted_count": attempted,
            "successful_count": successful,
            "failed_count": failed,
            "queue_size": statistics["total_messages"],
            "queued_count": statistics["queued_messages"],
            "permanently_failed_count": statistics["failed_messages"],
        }

    def retry_failed_message(
        self,
        message_id: str,
    ) -> bool:
        """Manually requeue a permanently failed notification."""

        return self.message_queue.retry_failed_message(message_id)

    def get_queue_statistics(self) -> Dict[str, int]:
        """Return notification queue statistics."""

        return self.message_queue.get_statistics()
