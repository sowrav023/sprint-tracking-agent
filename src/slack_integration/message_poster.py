"""High-level message posting for Slack integration."""

from __future__ import annotations

import time
from typing import Any, Dict, List, Optional

from src.logger import get_logger
from src.models import Alert, DailySummary, Retrospective
from src.reporting.slack_formatter import SlackFormatter
from src.slack_integration.message_queue import MessageQueue
from src.slack_integration.slack_client import (
    SlackAPIError,
    SlackClient,
    SlackRateLimitError,
)

logger = get_logger(__name__)


class MessagePoster:
    """High-level message posting interface for Slack."""

    MAX_RETRIES = 2
    INITIAL_DELAY = 1
    MAX_DELAY = 4

    def __init__(
        self,
        slack_client: SlackClient,
    ):
        """Initialize message poster."""

        self.slack_client = slack_client

        if (
            getattr(
                self.slack_client,
                "message_queue",
                None,
            )
            is None
        ):
            self.slack_client.message_queue = (
                MessageQueue()
            )

    def post_daily_standup(
        self,
        channel: str,
        summary: DailySummary,
    ) -> Dict[str, Any]:
        """Post daily standup."""

        formatted = (
            SlackFormatter.format_daily_standup(
                summary
            )
        )

        try:

            result = self._post_with_retry(
                channel=channel,
                blocks=formatted.get(
                    "blocks"
                ),
                text=formatted.get(
                    "text",
                    "Daily Standup",
                ),
            )

            logger.info(
                "Posted daily standup",
                channel=channel,
            )

            return result

        except SlackRateLimitError:

            logger.warning(
                "Rate limited while posting standup",
                channel=channel,
            )

            self._enqueue_once(
                channel=channel,
                blocks=formatted.get(
                    "blocks",
                    [],
                ),
                text=formatted.get(
                    "text",
                    "Daily Standup",
                ),
                priority=5,
            )

            raise

    def post_alert(
        self,
        channel: str,
        alert: Alert,
        mention_on_call: bool = False,
    ) -> Dict[str, Any]:
        """Post alert."""

        formatted = (
            SlackFormatter.format_alert(
                alert
            )
        )

        try:

            result = self._post_with_retry(
                channel=channel,
                blocks=formatted.get(
                    "blocks"
                ),
                text=formatted.get(
                    "text",
                    f"Alert: {alert.message}",
                ),
            )

            logger.info(
                "Posted alert",
                channel=channel,
            )

            return result

        except SlackRateLimitError:

            logger.warning(
                "Rate limited while posting alert",
                channel=channel,
            )

            self._enqueue_once(
                channel=channel,
                blocks=formatted.get(
                    "blocks",
                    [],
                ),
                text=formatted.get(
                    "text",
                    f"Alert: {alert.message}",
                ),
                priority=10,
            )

            raise

    def post_alert_batch(
        self,
        channel: str,
        alerts: List[Alert],
    ) -> Dict[str, Any]:
        """Post alert batch."""

        if not alerts:

            return {
                "success": False,
                "error": "No alerts to post",
            }

        formatted = (
            SlackFormatter.format_alert_batch(
                alerts
            )
        )

        try:

            result = self._post_with_retry(
                channel=channel,
                blocks=formatted.get(
                    "blocks"
                ),
                text=formatted.get(
                    "text",
                    f"{len(alerts)} Alert(s)",
                ),
            )

            logger.info(
                "Posted alert batch",
                channel=channel,
                count=len(alerts),
            )

            return result

        except SlackRateLimitError:

            logger.warning(
                "Rate limited while posting alert batch",
                channel=channel,
            )

            self._enqueue_once(
                channel=channel,
                blocks=formatted.get(
                    "blocks",
                    [],
                ),
                text=formatted.get(
                    "text",
                    f"{len(alerts)} Alert(s)",
                ),
                priority=10,
            )

            raise

    def post_retrospective(
        self,
        channel: str,
        retrospective: Retrospective,
    ) -> Dict[str, Any]:
        """Post retrospective."""

        formatted = (
            SlackFormatter.format_retrospective(
                retrospective
            )
        )

        try:

            result = self._post_with_retry(
                channel=channel,
                blocks=formatted.get(
                    "blocks"
                ),
                text=formatted.get(
                    "text",
                    "Retrospective",
                ),
            )

            logger.info(
                "Posted retrospective",
                channel=channel,
            )

            return result

        except SlackRateLimitError:

            logger.warning(
                "Rate limited while posting retrospective",
                channel=channel,
            )

            self._enqueue_once(
                channel=channel,
                blocks=formatted.get(
                    "blocks",
                    [],
                ),
                text=formatted.get(
                    "text",
                    "Retrospective",
                ),
                priority=5,
            )

            raise

    def _enqueue_once(
        self,
        channel: str,
        blocks: List[Dict[str, Any]],
        text: str,
        priority: int,
    ) -> None:
        """Queue exactly one message."""

        self.slack_client.queue_message(
            channel=channel,
            blocks=blocks,
            text=text,
            priority=priority,
        )

    def _post_with_retry(
        self,
        channel: str,
        blocks: Optional[
            List[Dict[str, Any]]
        ] = None,
        text: str = "",
        thread_ts: Optional[str] = None,
        reply_broadcast: bool = False,
    ) -> Dict[str, Any]:
        """Post message with retry logic."""

        delay = self.INITIAL_DELAY

        last_error: Optional[
            Exception
        ] = None

        for attempt in range(
            self.MAX_RETRIES + 1
        ):

            try:

                # IMPORTANT:
                # use internal method to avoid nested retries
                return (
                    self.slack_client
                    ._post_message_internal(
                        channel=channel,
                        blocks=blocks,
                        text=text,
                        thread_ts=thread_ts,
                        reply_broadcast=reply_broadcast,
                    )
                )

            except SlackRateLimitError as exc:

                last_error = exc

                if (
                    attempt
                    >= self.MAX_RETRIES
                ):
                    raise

                logger.warning(
                    "Slack rate limited",
                    attempt=attempt + 1,
                    retry_delay=delay,
                )

                time.sleep(delay)

                delay = min(
                    delay * 2,
                    self.MAX_DELAY,
                )

            except SlackAPIError as exc:

                last_error = exc

                if (
                    attempt
                    >= self.MAX_RETRIES
                ):
                    raise

                logger.warning(
                    "Slack API error encountered",
                    attempt=attempt + 1,
                    max_attempts=(
                        self.MAX_RETRIES + 1
                    ),
                    delay=delay,
                    error=str(exc),
                )

                time.sleep(delay)

                delay = min(
                    delay * 2,
                    self.MAX_DELAY,
                )

        raise (
            last_error
            or SlackAPIError(
                "Unknown error posting message"
            )
        )

    def process_queued_messages(
        self,
    ) -> Dict[str, Any]:
        """Process queued messages."""

        queue = (
            self.slack_client.message_queue
        )

        successful = 0
        failed = 0

        while len(queue) > 0:

            try:

                message = queue.dequeue()

                if message is None:
                    break

                self._post_with_retry(
                    channel=message["channel"],
                    blocks=message.get(
                        "blocks"
                    ),
                    text=message.get(
                        "text",
                        "",
                    ),
                    thread_ts=message.get(
                        "thread_ts"
                    ),
                    reply_broadcast=message.get(
                        "reply_broadcast",
                        False,
                    ),
                )

                successful += 1

            except (
                SlackRateLimitError,
                SlackAPIError,
                StopIteration,
            ):

                failed += 1

            except Exception as exc:

                logger.error(
                    "Unexpected queue processing error",
                    error=str(exc),
                )

                failed += 1

        return {
            "success": True,
            "successful_count": successful,
            "failed_count": failed,
            "queue_size": len(queue),
        }