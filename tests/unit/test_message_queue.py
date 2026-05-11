"""Unit tests for message queue."""

import json
import os
import tempfile
from datetime import datetime

import pytest

from src.slack_integration.message_queue import MessageQueue


class TestMessageQueueInitialization:
    """Test MessageQueue initialization."""

    def test_init_default(self) -> None:
        """Test initialization with default settings."""
        queue = MessageQueue()

        assert queue.size() == 0
        assert queue.is_empty() is True

    def test_init_with_persistence_dir(self) -> None:
        """Test initialization with persistence directory."""
        with tempfile.TemporaryDirectory() as tmpdir:
            queue = MessageQueue(persistence_dir=tmpdir)

            assert queue.persistence_dir == tmpdir
            assert os.path.exists(tmpdir)

    def test_init_creates_persistence_dir(self) -> None:
        """Test that initialization creates persistence directory."""
        with tempfile.TemporaryDirectory() as tmpdir:
            persistence_dir = os.path.join(tmpdir, "queue")
            queue = MessageQueue(persistence_dir=persistence_dir)

            assert os.path.exists(persistence_dir)


class TestMessageQueueEnqueueDequeue:
    """Test enqueue and dequeue operations."""

    @pytest.fixture
    def queue(self) -> MessageQueue:
        """Create a MessageQueue instance."""
        return MessageQueue()

    def test_enqueue_single_message(self, queue: MessageQueue) -> None:
        """Test enqueueing a single message."""
        queue.enqueue(channel="C123456", text="Test message")

        assert queue.size() == 1
        assert queue.is_empty() is False

    def test_enqueue_multiple_messages(self, queue: MessageQueue) -> None:
        """Test enqueueing multiple messages."""
        queue.enqueue(channel="C123456", text="Message 1")
        queue.enqueue(channel="C123456", text="Message 2")
        queue.enqueue(channel="C123456", text="Message 3")

        assert queue.size() == 3

    def test_dequeue_single_message(self, queue: MessageQueue) -> None:
        """Test dequeueing a single message."""
        queue.enqueue(channel="C123456", text="Test message")

        message = queue.dequeue()

        assert message is not None
        assert message["channel"] == "C123456"
        assert message["text"] == "Test message"
        assert queue.size() == 0

    def test_dequeue_empty_queue(self, queue: MessageQueue) -> None:
        """Test dequeueing from empty queue."""
        message = queue.dequeue()

        assert message is None

    def test_dequeue_priority_order(self, queue: MessageQueue) -> None:
        """Test that messages are dequeued in priority order."""
        queue.enqueue(channel="C123456", text="Low", priority=1)
        queue.enqueue(channel="C123456", text="High", priority=10)
        queue.enqueue(channel="C123456", text="Medium", priority=5)

        # Dequeue should return highest priority first
        message1 = queue.dequeue()
        assert message1["text"] == "High"

        message2 = queue.dequeue()
        assert message2["text"] == "Medium"

        message3 = queue.dequeue()
        assert message3["text"] == "Low"


class TestMessageQueuePeek:
    """Test peek operation."""

    @pytest.fixture
    def queue(self) -> MessageQueue:
        """Create a MessageQueue instance."""
        return MessageQueue()

    def test_peek_single_message(self, queue: MessageQueue) -> None:
        """Test peeking at a single message."""
        queue.enqueue(channel="C123456", text="Test message")

        message = queue.peek()

        assert message is not None
        assert message["text"] == "Test message"
        assert queue.size() == 1  # Message should still be in queue

    def test_peek_empty_queue(self, queue: MessageQueue) -> None:
        """Test peeking at empty queue."""
        message = queue.peek()

        assert message is None

    def test_peek_highest_priority(self, queue: MessageQueue) -> None:
        """Test that peek returns highest priority message."""
        queue.enqueue(channel="C123456", text="Low", priority=1)
        queue.enqueue(channel="C123456", text="High", priority=10)

        message = queue.peek()

        assert message["text"] == "High"
        assert queue.size() == 2  # Both messages should still be in queue


class TestMessageQueueClear:
    """Test clear operation."""

    @pytest.fixture
    def queue(self) -> MessageQueue:
        """Create a MessageQueue instance."""
        return MessageQueue()

    def test_clear_queue(self, queue: MessageQueue) -> None:
        """Test clearing queue."""
        queue.enqueue(channel="C123456", text="Message 1")
        queue.enqueue(channel="C123456", text="Message 2")

        assert queue.size() == 2

        queue.clear()

        assert queue.size() == 0
        assert queue.is_empty() is True

    def test_clear_empty_queue(self, queue: MessageQueue) -> None:
        """Test clearing empty queue."""
        queue.clear()

        assert queue.size() == 0


class TestMessageQueueGetAll:
    """Test getting all messages."""

    @pytest.fixture
    def queue(self) -> MessageQueue:
        """Create a MessageQueue instance."""
        return MessageQueue()

    def test_get_all_messages(self, queue: MessageQueue) -> None:
        """Test getting all messages."""
        queue.enqueue(channel="C123456", text="Message 1", priority=1)
        queue.enqueue(channel="C123456", text="Message 2", priority=10)
        queue.enqueue(channel="C123456", text="Message 3", priority=5)

        messages = queue.get_all_messages()

        assert len(messages) == 3
        # Should be sorted by priority (highest first)
        assert messages[0]["text"] == "Message 2"
        assert messages[1]["text"] == "Message 3"
        assert messages[2]["text"] == "Message 1"

    def test_get_all_messages_empty(self, queue: MessageQueue) -> None:
        """Test getting all messages from empty queue."""
        messages = queue.get_all_messages()

        assert messages == []


class TestMessageQueueRemove:
    """Test removing messages."""

    @pytest.fixture
    def queue(self) -> MessageQueue:
        """Create a MessageQueue instance."""
        return MessageQueue()

    def test_remove_message(self, queue: MessageQueue) -> None:
        """Test removing a specific message."""
        queue.enqueue(channel="C123456", text="Message 1")
        queue.enqueue(channel="C123456", text="Message 2")

        messages = queue.get_all_messages()
        message_to_remove = messages[0]

        result = queue.remove_message(message_to_remove)

        assert result is True
        assert queue.size() == 1

    def test_remove_nonexistent_message(self, queue: MessageQueue) -> None:
        """Test removing nonexistent message."""
        queue.enqueue(channel="C123456", text="Message 1")

        fake_message = {"channel": "C999999", "text": "Fake"}
        result = queue.remove_message(fake_message)

        assert result is False
        assert queue.size() == 1


class TestMessageQueuePersistence:
    """Test persistence to disk."""

    def test_save_to_disk(self) -> None:
        """Test saving queue to disk."""
        with tempfile.TemporaryDirectory() as tmpdir:
            queue = MessageQueue(persistence_dir=tmpdir)

            queue.enqueue(channel="C123456", text="Message 1")
            queue.enqueue(channel="C123456", text="Message 2")

            # Check that file was created
            queue_file = os.path.join(tmpdir, "slack_message_queue.json")
            assert os.path.exists(queue_file)

            # Verify file contents
            with open(queue_file, "r") as f:
                data = json.load(f)
                assert len(data) == 2

    def test_load_from_disk(self) -> None:
        """Test loading queue from disk."""
        with tempfile.TemporaryDirectory() as tmpdir:
            # Create and populate queue
            queue1 = MessageQueue(persistence_dir=tmpdir)
            queue1.enqueue(channel="C123456", text="Message 1")
            queue1.enqueue(channel="C123456", text="Message 2")

            # Create new queue and verify it loads persisted messages
            queue2 = MessageQueue(persistence_dir=tmpdir)

            assert queue2.size() == 2
            messages = queue2.get_all_messages()
            assert messages[0]["text"] in ["Message 1", "Message 2"]

    def test_persistence_survives_restart(self) -> None:
        """Test that persistence survives queue restart."""
        with tempfile.TemporaryDirectory() as tmpdir:
            # Create queue and add messages
            queue1 = MessageQueue(persistence_dir=tmpdir)
            queue1.enqueue(channel="C123456", text="Message 1", priority=5)
            queue1.enqueue(channel="C123456", text="Message 2", priority=10)

            # Create new queue instance
            queue2 = MessageQueue(persistence_dir=tmpdir)

            # Verify messages are restored
            assert queue2.size() == 2
            message = queue2.dequeue()
            assert message["text"] == "Message 2"  # Highest priority


class TestMessageQueueStatistics:
    """Test queue statistics."""

    @pytest.fixture
    def queue(self) -> MessageQueue:
        """Create a MessageQueue instance."""
        return MessageQueue()

    def test_get_statistics_empty(self, queue: MessageQueue) -> None:
        """Test statistics for empty queue."""
        stats = queue.get_statistics()

        assert stats["total_messages"] == 0
        assert stats["average_priority"] == 0

    def test_get_statistics_with_messages(self, queue: MessageQueue) -> None:
        """Test statistics with messages."""
        queue.enqueue(channel="C123456", text="Message 1", priority=5)
        queue.enqueue(channel="C123456", text="Message 2", priority=10)
        queue.enqueue(channel="C789012", text="Message 3", priority=3)

        stats = queue.get_statistics()

        assert stats["total_messages"] == 3
        assert stats["max_priority"] == 10
        assert stats["min_priority"] == 3
        assert stats["by_channel"]["C123456"] == 2
        assert stats["by_channel"]["C789012"] == 1


class TestMessageQueueFiltering:
    """Test message filtering."""

    @pytest.fixture
    def queue(self) -> MessageQueue:
        """Create a MessageQueue instance."""
        return MessageQueue()

    def test_get_messages_by_channel(self, queue: MessageQueue) -> None:
        """Test getting messages by channel."""
        queue.enqueue(channel="C123456", text="Message 1")
        queue.enqueue(channel="C123456", text="Message 2")
        queue.enqueue(channel="C789012", text="Message 3")

        messages = queue.get_messages_by_channel("C123456")

        assert len(messages) == 2
        assert all(m["channel"] == "C123456" for m in messages)

    def test_get_messages_by_priority(self, queue: MessageQueue) -> None:
        """Test getting messages by priority."""
        queue.enqueue(channel="C123456", text="Message 1", priority=1)
        queue.enqueue(channel="C123456", text="Message 2", priority=5)
        queue.enqueue(channel="C123456", text="Message 3", priority=10)

        messages = queue.get_messages_by_priority(min_priority=5)

        assert len(messages) == 2
        assert all(m["priority"] >= 5 for m in messages)


class TestMessageQueueRetry:
    """Test message retry functionality."""

    @pytest.fixture
    def queue(self) -> MessageQueue:
        """Create a MessageQueue instance."""
        return MessageQueue()

    def test_retry_failed_message(self, queue: MessageQueue) -> None:
        """Test retrying a failed message."""
        queue.enqueue(channel="C123456", text="Message 1", priority=5)

        message = queue.dequeue()
        original_priority = message["priority"]

        queue.retry_failed_message(message, retry_count=1)

        assert queue.size() == 1
        retried_message = queue.peek()
        assert retried_message["priority"] > original_priority
        assert retried_message["retry_count"] == 1

    def test_retry_increments_priority(self, queue: MessageQueue) -> None:
        """Test that retry increments priority."""
        queue.enqueue(channel="C123456", text="Message 1", priority=5)

        message = queue.dequeue()
        queue.retry_failed_message(message, retry_count=2)

        retried_message = queue.peek()
        assert retried_message["priority"] == 5 + (2 * 2)  # Original + (retry_count * 2)


class TestMessageQueueBlocks:
    """Test message queue with blocks."""

    @pytest.fixture
    def queue(self) -> MessageQueue:
        """Create a MessageQueue instance."""
        return MessageQueue()

    def test_enqueue_with_blocks(self, queue: MessageQueue) -> None:
        """Test enqueueing message with blocks."""
        blocks = [{"type": "section", "text": {"type": "mrkdwn", "text": "Test"}}]

        queue.enqueue(channel="C123456", blocks=blocks, text="Test")

        message = queue.dequeue()
        assert message["blocks"] == blocks

    def test_enqueue_with_thread_ts(self, queue: MessageQueue) -> None:
        """Test enqueueing threaded message."""
        queue.enqueue(
            channel="C123456",
            text="Reply",
            thread_ts="1234567890.000000",
            reply_broadcast=True,
        )

        message = queue.dequeue()
        assert message["thread_ts"] == "1234567890.000000"
        assert message["reply_broadcast"] is True
