
"""Persistent priority queue for Microsoft Teams notifications."""

from __future__ import annotations

import json
import uuid
from collections import deque
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Deque, Dict, List, Optional


class TeamsMessageQueue:
    """Priority queue with persistent storage and retry support."""

    QUEUE_FILE_NAME = "teams_message_queue.json"

    def __init__(self, persistence_dir: Optional[str] = None):
        self._queue: Deque[Dict[str, Any]] = deque()
        self.persistence_dir = persistence_dir
        self.queue_file: Optional[Path] = None

        if persistence_dir:
            directory = Path(persistence_dir)
            directory.mkdir(parents=True, exist_ok=True)
            self.queue_file = directory / self.QUEUE_FILE_NAME
            self.load_from_disk()

    def __len__(self) -> int:
        return len(self._queue)

    def size(self) -> int:
        return len(self._queue)

    def is_empty(self) -> bool:
        return not self._queue

    def _sort(self) -> None:
        self._queue = deque(
            sorted(
                self._queue,
                key=lambda item: (
                    -item.get("priority", 5),
                    item.get("queued_at", ""),
                ),
            )
        )

    def _persist(self) -> None:
        if self.queue_file:
            self.save_to_disk()

    def enqueue(
        self,
        payload: Dict[str, Any],
        message_type: str,
        priority: int = 5,
        max_retries: int = 3,
    ) -> str:
        """Add an Adaptive Card payload to the queue."""

        if not isinstance(payload, dict) or not payload:
            raise ValueError("Payload must be a non-empty dictionary")

        if not message_type:
            raise ValueError("Message type is required")

        if priority < 1:
            raise ValueError("Priority must be at least 1")

        if max_retries < 0:
            raise ValueError("Max retries cannot be negative")

        message_id = str(uuid.uuid4())

        message = {
            "message_id": message_id,
            "message_type": message_type,
            "payload": payload,
            "priority": priority,
            "retry_count": 0,
            "max_retries": max_retries,
            "status": "queued",
            "queued_at": datetime.now(UTC).isoformat(),
            "last_error": None,
        }

        self._queue.append(message)
        self._sort()
        self._persist()

        return message_id

    def peek(self) -> Optional[Dict[str, Any]]:
        if not self._queue:
            return None
        return self._queue[0].copy()

    def get_all_messages(self) -> List[Dict[str, Any]]:
        return [message.copy() for message in self._queue]

    def get_message(
        self,
        message_id: str,
    ) -> Optional[Dict[str, Any]]:
        for message in self._queue:
            if message["message_id"] == message_id:
                return message.copy()
        return None

    def mark_delivered(self, message_id: str) -> bool:
        """Remove a successfully delivered message."""

        for message in list(self._queue):
            if message["message_id"] == message_id:
                self._queue.remove(message)
                self._persist()
                return True

        return False

    def mark_failed(
        self,
        message_id: str,
        error: str,
    ) -> bool:
        """Increment retry count or retain as permanently failed."""

        for message in self._queue:
            if message["message_id"] != message_id:
                continue

            message["retry_count"] += 1
            message["last_error"] = str(error)
            message["last_attempt_at"] = datetime.now(UTC).isoformat()

            if message["retry_count"] >= message["max_retries"]:
                message["status"] = "failed"
            else:
                message["status"] = "queued"

            self._sort()
            self._persist()
            return True

        return False

    def dequeue(self) -> Optional[Dict[str, Any]]:
        """Return the next queued message without removing it."""

        for message in self._queue:
            if message["status"] == "queued":
                return message.copy()

        return None

    def retry_failed_message(self, message_id: str) -> bool:
        """Manually requeue a permanently failed message."""

        for message in self._queue:
            if message["message_id"] == message_id:
                if message["status"] != "failed":
                    return False

                message["retry_count"] = 0
                message["status"] = "queued"
                message["last_error"] = None
                message["queued_at"] = datetime.now(UTC).isoformat()

                self._sort()
                self._persist()
                return True

        return False

    def get_statistics(self) -> Dict[str, int]:
        return {
            "total_messages": len(self._queue),
            "queued_messages": sum(
                message["status"] == "queued"
                for message in self._queue
            ),
            "failed_messages": sum(
                message["status"] == "failed"
                for message in self._queue
            ),
        }

    def save_to_disk(self) -> bool:
        if not self.queue_file:
            return False

        try:
            self.queue_file.parent.mkdir(
                parents=True,
                exist_ok=True,
            )

            temporary_file = self.queue_file.with_suffix(".tmp")

            with temporary_file.open("w", encoding="utf-8") as file:
                json.dump(list(self._queue), file, indent=2)

            temporary_file.replace(self.queue_file)
            return True

        except (OSError, TypeError, ValueError):
            return False

    def load_from_disk(self) -> bool:
        if not self.queue_file or not self.queue_file.exists():
            return False

        try:
            with self.queue_file.open("r", encoding="utf-8") as file:
                data = json.load(file)

            if not isinstance(data, list):
                raise ValueError("Queue file must contain a JSON list")

            self._queue = deque(data)
            self._sort()
            return True

        except (OSError, json.JSONDecodeError, ValueError, TypeError):
            self._queue = deque()
            return False
