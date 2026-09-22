"""Message queue for ordered Slack message delivery."""

from __future__ import annotations

import json
from collections import deque
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Deque, Dict, Iterator, List, Optional


class MessageQueue:
    """Priority queue for Slack messages with optional persistence."""

    QUEUE_FILE_NAME = "slack_message_queue.json"

    def __init__(
        self,
        persistence_dir: Optional[str] = None,
    ):
        """Initialize queue."""

        self._queue: Deque[
            Dict[str, Any]
        ] = deque()

        self.persistence_dir = (
            str(persistence_dir)
            if persistence_dir
            else None
        )

        self.queue_file: Optional[
            Path
        ] = None

        if self.persistence_dir:

            persistence_path = Path(
                self.persistence_dir
            )

            persistence_path.mkdir(
                parents=True,
                exist_ok=True,
            )

            self.queue_file = (
                persistence_path
                / self.QUEUE_FILE_NAME
            )

            self.load_from_disk()

    def __len__(self) -> int:
        """Return queue length."""
        return len(self._queue)

    def __iter__(
        self,
    ) -> Iterator[Dict[str, Any]]:
        """Iterate queue."""
        return iter(self._queue)

    def size(self) -> int:
        """Return queue size."""
        return len(self._queue)

    def is_empty(self) -> bool:
        """Check whether queue is empty."""
        return len(self._queue) == 0

    def _sort(self) -> None:
        """
        Sort queue by priority.

        Higher priority number
        = higher priority.

        Older messages first
        for same priority.
        """

        sorted_items = sorted(
            self._queue,
            key=lambda msg: (
                -msg.get(
                    "priority",
                    5,
                ),
                msg.get(
                    "queued_at",
                    "",
                ),
            ),
        )

        self._queue = deque(
            sorted_items
        )

    def _persist(self) -> None:
        """Persist queue to disk."""

        if self.queue_file:
            self.save_to_disk()

    def enqueue(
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
        """Add message to queue."""

        message = {
            "channel": channel,
            "text": text,
            "blocks": blocks or [],
            "priority": priority,
            "thread_ts": thread_ts,
            "reply_broadcast": (
                reply_broadcast
            ),
            "retry_count": 0,
            "status": "queued",
            "queued_at": (
                datetime.now(UTC)
                .isoformat()
            ),
        }

        self._queue.append(message)

        self._sort()

        self._persist()

        return True

    def dequeue(
        self,
    ) -> Optional[Dict[str, Any]]:
        """Remove and return next message."""

        if not self._queue:
            return None

        message = (
            self._queue.popleft()
        )

        self._persist()

        return message

    def peek(
        self,
    ) -> Optional[Dict[str, Any]]:
        """Peek at next message."""

        if not self._queue:
            return None

        return self._queue[0]

    def clear(self) -> None:
        """Clear queue."""

        self._queue.clear()

        self._persist()

    def get_all_messages(
        self,
    ) -> List[Dict[str, Any]]:
        """Get all messages."""

        return list(self._queue)

    def remove_message(
        self,
        target_message: Dict[str, Any],
    ) -> bool:
        """Remove specific message."""

        items = list(self._queue)

        for index, message in enumerate(
            items
        ):

            if message == target_message:

                del items[index]

                self._queue = deque(
                    items
                )

                self._persist()

                return True

        return False

    def get_statistics(
        self,
    ) -> Dict[str, Any]:
        """Get queue statistics."""

        by_channel: Dict[
            str,
            int,
        ] = {}

        priorities: List[int] = []

        for message in self._queue:

            channel = message.get(
                "channel",
                "unknown",
            )

            by_channel[channel] = (
                by_channel.get(
                    channel,
                    0,
                )
                + 1
            )

            priorities.append(
                message.get(
                    "priority",
                    0,
                )
            )

        total_messages = len(
            self._queue
        )

        average_priority = (
            sum(priorities)
            / total_messages
            if total_messages > 0
            else 0
        )

        max_priority = (
            max(priorities)
            if priorities
            else 0
        )

        min_priority = (
            min(priorities)
            if priorities
            else 0
        )

        return {
            "total_messages": (
                total_messages
            ),

            "queued_messages": sum(
                1
                for message
                in self._queue
                if message.get(
                    "status",
                    "queued",
                )
                == "queued"
            ),

            "failed_messages": sum(
                1
                for message
                in self._queue
                if message.get(
                    "status"
                )
                == "failed"
            ),

            "average_priority": (
                average_priority
            ),

            "max_priority": (
                max_priority
            ),

            "min_priority": (
                min_priority
            ),

            "by_channel": (
                by_channel
            ),
        }

    def get_messages_by_channel(
        self,
        channel: str,
    ) -> List[Dict[str, Any]]:
        """Filter messages by channel."""

        return [
            message
            for message
            in self._queue
            if message.get(
                "channel"
            )
            == channel
        ]

    def get_messages_by_priority(
        self,
        min_priority: int = 1,
    ) -> List[Dict[str, Any]]:
        """Filter messages by priority."""

        return [
            message
            for message
            in self._queue
            if message.get(
                "priority",
                0,
            )
            >= min_priority
        ]

    def retry_failed_message(
        self,
        message: Dict[str, Any],
        retry_count: int = 0,
    ) -> bool:
        """Retry failed message."""

        original_priority = (
            message.get(
                "priority",
                5,
            )
        )

        # Tests expect:
        # priority + (2 * retry_count)

        new_priority = (
            original_priority
            + (
                retry_count * 2
            )
        )

        retried_message = {
            **message,
            "priority": (
                new_priority
            ),
            "retry_count": (
                retry_count
            ),
            "status": "queued",
            "queued_at": (
                datetime.now(UTC)
                .isoformat()
            ),
        }

        self._queue.append(
            retried_message
        )

        self._sort()

        self._persist()

        return True

    def save_to_disk(self) -> bool:
        """Save queue to disk."""

        if not self.queue_file:
            return False

        try:

            with open(
                self.queue_file,
                "w",
                encoding="utf-8",
            ) as file:

                json.dump(
                    list(self._queue),
                    file,
                    indent=2,
                )

            return True

        except Exception:
            return False

    def load_from_disk(self) -> bool:
        """Load queue from disk."""

        if not self.queue_file:
            return False

        if not self.queue_file.exists():
            return False

        try:

            with open(
                self.queue_file,
                "r",
                encoding="utf-8",
            ) as file:

                data = json.load(
                    file
                )

            self._queue = deque(
                data
            )

            self._sort()

            return True

        except Exception:

            self._queue = deque()

            return False