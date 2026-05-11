"""Unit tests for message posting functionality."""

from datetime import datetime
from unittest.mock import MagicMock, Mock, patch

import pytest

from src.models import Alert, AlertSeverity, AlertType, DailySummary, Retrospective
from src.slack_integration import SlackAPIError, SlackClient, SlackRateLimitError
from src.slack_integration.message_poster import MessagePoster


class TestMessagePosterInitialization:
    """Test MessagePoster initialization."""

    def test_init_with_slack_client(self) -> None:
        """Test initialization with SlackClient."""
        client = SlackClient("xoxb-1234567890-1234567890-abcdefghijklmnop")
        poster = MessagePoster(client)

        assert poster.slack_client == client
        assert poster.MAX_RETRIES == 2
        assert poster.INITIAL_DELAY == 1

    def test_init_stores_client_reference(self) -> None:
        """Test that initialization stores client reference."""
        client = SlackClient("xoxb-1234567890-1234567890-abcdefghijklmnop")
        poster = MessagePoster(client)

        assert poster.slack_client is client


class TestMessagePosterDailyStandup:
    """Test daily standup posting."""

    @pytest.fixture
    def client(self) -> SlackClient:
        """Create a SlackClient instance."""
        return SlackClient("xoxb-1234567890-1234567890-abcdefghijklmnop")

    @pytest.fixture
    def poster(self, client: SlackClient) -> MessagePoster:
        """Create a MessagePoster instance."""
        return MessagePoster(client)

    @pytest.fixture
    def summary(self) -> DailySummary:
        """Create a sample DailySummary."""
        return DailySummary(
            sprint_id="SPRINT-1",
            board_id="BOARD-1",
            sprint_name="Sprint 1",
            generated_at=datetime.utcnow(),
            health_score=75,
            health_classification="At Risk",
            completion_percentage=60.0,
            completed_today=["ISSUE-1", "ISSUE-2"],
            in_progress=["ISSUE-3", "ISSUE-4"],
            blockers=["ISSUE-5"],
            stale_issues=["ISSUE-6"],
            overloaded_engineers=["Engineer 1"],
            top_risks=["ISSUE-7"],
            at_risk_issues=["ISSUE-7"],
            recommended_focus=["Focus on blockers"],
            completion_probability=65.0,
            spillover_risk="Medium",
            jira_board_url="https://jira.example.com/board/1",
            metrics={},
        )

    @patch("src.slack_integration.slack_client.requests.post")
    def test_post_daily_standup_success(
        self, mock_post: Mock, poster: MessagePoster, summary: DailySummary
    ) -> None:
        """Test successful daily standup posting."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "ok": True,
            "channel": "C123456",
            "ts": "1234567890.123456",
        }
        mock_post.return_value = mock_response

        result = poster.post_daily_standup(channel="C123456", summary=summary)

        assert result["success"] is True
        assert result["channel"] == "C123456"
        assert result["ts"] == "1234567890.123456"

    @patch("src.slack_integration.slack_client.requests.post")
    def test_post_daily_standup_with_retry(
        self, mock_post: Mock, poster: MessagePoster, summary: DailySummary
    ) -> None:
        """Test daily standup posting with retry."""
        mock_response_fail = MagicMock()
        mock_response_fail.status_code = 500
        mock_response_fail.text = "Internal Server Error"

        mock_response_success = MagicMock()
        mock_response_success.status_code = 200
        mock_response_success.json.return_value = {
            "ok": True,
            "channel": "C123456",
            "ts": "1234567890.123456",
        }

        mock_post.side_effect = [mock_response_fail, mock_response_success]

        result = poster.post_daily_standup(channel="C123456", summary=summary)

        assert result["success"] is True
        assert mock_post.call_count == 2

    @patch("src.slack_integration.slack_client.requests.post")
    def test_post_daily_standup_rate_limited(
        self, mock_post: Mock, poster: MessagePoster, summary: DailySummary
    ) -> None:
        """Test daily standup posting with rate limiting."""
        mock_response = MagicMock()
        mock_response.status_code = 429
        mock_response.headers = {"Retry-After": "5"}
        mock_post.return_value = mock_response

        with pytest.raises(SlackRateLimitError):
            poster.post_daily_standup(channel="C123456", summary=summary)

        # Verify message was queued
        assert len(poster.slack_client.message_queue) == 1

    @patch("src.slack_integration.slack_client.requests.post")
    def test_post_daily_standup_api_error(
        self, mock_post: Mock, poster: MessagePoster, summary: DailySummary
    ) -> None:
        """Test daily standup posting with API error."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "ok": False,
            "error": "channel_not_found",
        }
        mock_post.return_value = mock_response

        with pytest.raises(SlackAPIError):
            poster.post_daily_standup(channel="C123456", summary=summary)


class TestMessagePosterAlert:
    """Test alert posting."""

    @pytest.fixture
    def client(self) -> SlackClient:
        """Create a SlackClient instance."""
        return SlackClient("xoxb-1234567890-1234567890-abcdefghijklmnop")

    @pytest.fixture
    def poster(self, client: SlackClient) -> MessagePoster:
        """Create a MessagePoster instance."""
        return MessagePoster(client)

    @pytest.fixture
    def alert(self) -> Alert:
        """Create a sample Alert."""
        return Alert(
            alert_id="ALERT-1",
            sprint_id="SPRINT-1",
            board_id="BOARD-1",
            alert_type=AlertType.BLOCKED_ISSUE,
            severity=AlertSeverity.HIGH,
            timestamp=datetime.utcnow(),
            issue_key="ISSUE-1",
            message="Issue is blocked",
            recommended_action="Resolve blocker",
            affected_issues=["ISSUE-2"],
        )

    @patch("src.slack_integration.slack_client.requests.post")
    def test_post_alert_success(
        self, mock_post: Mock, poster: MessagePoster, alert: Alert
    ) -> None:
        """Test successful alert posting."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "ok": True,
            "channel": "C123456",
            "ts": "1234567890.123456",
        }
        mock_post.return_value = mock_response

        result = poster.post_alert(channel="C123456", alert=alert)

        assert result["success"] is True
        assert result["channel"] == "C123456"

    @patch("src.slack_integration.slack_client.requests.post")
    def test_post_alert_with_retry(
        self, mock_post: Mock, poster: MessagePoster, alert: Alert
    ) -> None:
        """Test alert posting with retry."""
        mock_response_fail = MagicMock()
        mock_response_fail.status_code = 500
        mock_response_fail.text = "Internal Server Error"

        mock_response_success = MagicMock()
        mock_response_success.status_code = 200
        mock_response_success.json.return_value = {
            "ok": True,
            "channel": "C123456",
            "ts": "1234567890.123456",
        }

        mock_post.side_effect = [mock_response_fail, mock_response_success]

        result = poster.post_alert(channel="C123456", alert=alert)

        assert result["success"] is True
        assert mock_post.call_count == 2

    @patch("src.slack_integration.slack_client.requests.post")
    def test_post_alert_rate_limited(
        self, mock_post: Mock, poster: MessagePoster, alert: Alert
    ) -> None:
        """Test alert posting with rate limiting."""
        mock_response = MagicMock()
        mock_response.status_code = 429
        mock_response.headers = {"Retry-After": "5"}
        mock_post.return_value = mock_response

        with pytest.raises(SlackRateLimitError):
            poster.post_alert(channel="C123456", alert=alert)

        # Verify message was queued with high priority
        assert len(poster.slack_client.message_queue) == 1
        queued_message = list(poster.slack_client.message_queue)[0]
        assert queued_message["priority"] == 10

    @patch("src.slack_integration.slack_client.requests.post")
    def test_post_alert_critical_severity(
        self, mock_post: Mock, poster: MessagePoster
    ) -> None:
        """Test posting critical alert."""
        critical_alert = Alert(
            alert_id="ALERT-1",
            sprint_id="SPRINT-1",
            board_id="BOARD-1",
            alert_type=AlertType.BLOCKED_ISSUE,
            severity=AlertSeverity.CRITICAL,
            timestamp=datetime.utcnow(),
            issue_key="ISSUE-1",
            message="Critical issue blocked",
            recommended_action="Resolve immediately",
            affected_issues=["ISSUE-2"],
        )

        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "ok": True,
            "channel": "C123456",
            "ts": "1234567890.123456",
        }
        mock_post.return_value = mock_response

        result = poster.post_alert(channel="C123456", alert=critical_alert)

        assert result["success"] is True


class TestMessagePosterAlertBatch:
    """Test alert batch posting."""

    @pytest.fixture
    def client(self) -> SlackClient:
        """Create a SlackClient instance."""
        return SlackClient("xoxb-1234567890-1234567890-abcdefghijklmnop")

    @pytest.fixture
    def poster(self, client: SlackClient) -> MessagePoster:
        """Create a MessagePoster instance."""
        return MessagePoster(client)

    @pytest.fixture
    def alerts(self) -> list:
        """Create sample alerts."""
        return [
            Alert(
                alert_id=f"ALERT-{i}",
                sprint_id="SPRINT-1",
                board_id="BOARD-1",
                alert_type=AlertType.BLOCKED_ISSUE,
                severity=AlertSeverity.HIGH,
                timestamp=datetime.utcnow(),
                issue_key=f"ISSUE-{i}",
                message=f"Issue {i} is blocked",
                recommended_action="Resolve blocker",
                affected_issues=[],
            )
            for i in range(3)
        ]

    @patch("src.slack_integration.slack_client.requests.post")
    def test_post_alert_batch_success(
        self, mock_post: Mock, poster: MessagePoster, alerts: list
    ) -> None:
        """Test successful alert batch posting."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "ok": True,
            "channel": "C123456",
            "ts": "1234567890.123456",
        }
        mock_post.return_value = mock_response

        result = poster.post_alert_batch(channel="C123456", alerts=alerts)

        assert result["success"] is True
        assert result["channel"] == "C123456"

    @patch("src.slack_integration.slack_client.requests.post")
    def test_post_alert_batch_empty(self, mock_post: Mock, poster: MessagePoster) -> None:
        """Test posting empty alert batch."""
        result = poster.post_alert_batch(channel="C123456", alerts=[])

        assert result["success"] is False
        assert "No alerts" in result["error"]
        mock_post.assert_not_called()

    @patch("src.slack_integration.slack_client.requests.post")
    def test_post_alert_batch_rate_limited(
        self, mock_post: Mock, poster: MessagePoster, alerts: list
    ) -> None:
        """Test alert batch posting with rate limiting."""
        mock_response = MagicMock()
        mock_response.status_code = 429
        mock_response.headers = {"Retry-After": "5"}
        mock_post.return_value = mock_response

        with pytest.raises(SlackRateLimitError):
            poster.post_alert_batch(channel="C123456", alerts=alerts)

        # Verify message was queued
        assert len(poster.slack_client.message_queue) == 1


class TestMessagePosterRetrospective:
    """Test retrospective posting."""

    @pytest.fixture
    def client(self) -> SlackClient:
        """Create a SlackClient instance."""
        return SlackClient("xoxb-1234567890-1234567890-abcdefghijklmnop")

    @pytest.fixture
    def poster(self, client: SlackClient) -> MessagePoster:
        """Create a MessagePoster instance."""
        return MessagePoster(client)

    @pytest.fixture
    def retrospective(self) -> Retrospective:
        """Create a sample Retrospective."""
        return Retrospective(
            sprint_id="SPRINT-1",
            board_id="BOARD-1",
            sprint_name="Sprint 1",
            generated_at=datetime.utcnow(),
            planned_story_points=50,
            delivered_story_points=45,
            completion_rate=90.0,
            velocity=45,
            spillover_issues=["ISSUE-1"],
            spillover_story_points=5,
            bottleneck_issues=["ISSUE-2"],
            common_blockers=["API timeout"],
            team_execution_trends={},
            action_items=["Improve estimation"],
            comparison_to_previous={},
        )

    @patch("src.slack_integration.slack_client.requests.post")
    def test_post_retrospective_success(
        self, mock_post: Mock, poster: MessagePoster, retrospective: Retrospective
    ) -> None:
        """Test successful retrospective posting."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "ok": True,
            "channel": "C123456",
            "ts": "1234567890.123456",
        }
        mock_post.return_value = mock_response

        result = poster.post_retrospective(channel="C123456", retrospective=retrospective)

        assert result["success"] is True
        assert result["channel"] == "C123456"

    @patch("src.slack_integration.slack_client.requests.post")
    def test_post_retrospective_with_retry(
        self, mock_post: Mock, poster: MessagePoster, retrospective: Retrospective
    ) -> None:
        """Test retrospective posting with retry."""
        mock_response_fail = MagicMock()
        mock_response_fail.status_code = 500
        mock_response_fail.text = "Internal Server Error"

        mock_response_success = MagicMock()
        mock_response_success.status_code = 200
        mock_response_success.json.return_value = {
            "ok": True,
            "channel": "C123456",
            "ts": "1234567890.123456",
        }

        mock_post.side_effect = [mock_response_fail, mock_response_success]

        result = poster.post_retrospective(channel="C123456", retrospective=retrospective)

        assert result["success"] is True
        assert mock_post.call_count == 2


class TestMessagePosterRetryLogic:
    """Test retry logic."""

    @pytest.fixture
    def client(self) -> SlackClient:
        """Create a SlackClient instance."""
        return SlackClient("xoxb-1234567890-1234567890-abcdefghijklmnop")

    @pytest.fixture
    def poster(self, client: SlackClient) -> MessagePoster:
        """Create a MessagePoster instance."""
        return MessagePoster(client)

    @patch("src.slack_integration.slack_client.requests.post")
    def test_post_with_retry_success_first_attempt(
        self, mock_post: Mock, poster: MessagePoster
    ) -> None:
        """Test successful post on first attempt."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "ok": True,
            "channel": "C123456",
            "ts": "1234567890.123456",
        }
        mock_post.return_value = mock_response

        result = poster._post_with_retry(channel="C123456", text="Test")

        assert result["success"] is True
        assert mock_post.call_count == 1

    @patch("src.slack_integration.slack_client.requests.post")
    def test_post_with_retry_exponential_backoff(
        self, mock_post: Mock, poster: MessagePoster
    ) -> None:
        """Test exponential backoff on retries."""
        mock_response_fail = MagicMock()
        mock_response_fail.status_code = 500
        mock_response_fail.text = "Internal Server Error"

        mock_response_success = MagicMock()
        mock_response_success.status_code = 200
        mock_response_success.json.return_value = {
            "ok": True,
            "channel": "C123456",
            "ts": "1234567890.123456",
        }

        mock_post.side_effect = [
            mock_response_fail,
            mock_response_fail,
            mock_response_success,
        ]

        result = poster._post_with_retry(channel="C123456", text="Test")

        assert result["success"] is True
        assert mock_post.call_count == 3

    @patch("src.slack_integration.slack_client.requests.post")
    def test_post_with_retry_max_retries_exceeded(
        self, mock_post: Mock, poster: MessagePoster
    ) -> None:
        """Test failure after max retries exceeded."""
        mock_response = MagicMock()
        mock_response.status_code = 500
        mock_response.text = "Internal Server Error"
        mock_post.return_value = mock_response

        with pytest.raises(SlackAPIError):
            poster._post_with_retry(channel="C123456", text="Test")

        # Should attempt MAX_RETRIES + 1 times
        assert mock_post.call_count == poster.MAX_RETRIES + 1

    @patch("src.slack_integration.slack_client.requests.post")
    def test_post_with_retry_rate_limit_backoff(
        self, mock_post: Mock, poster: MessagePoster
    ) -> None:
        """Test backoff on rate limit."""
        mock_response_limit = MagicMock()
        mock_response_limit.status_code = 429
        mock_response_limit.headers = {"Retry-After": "1"}

        mock_response_success = MagicMock()
        mock_response_success.status_code = 200
        mock_response_success.json.return_value = {
            "ok": True,
            "channel": "C123456",
            "ts": "1234567890.123456",
        }

        mock_post.side_effect = [mock_response_limit, mock_response_success]

        result = poster._post_with_retry(channel="C123456", text="Test")

        assert result["success"] is True
        assert mock_post.call_count == 2


class TestMessagePosterQueueProcessing:
    """Test queued message processing."""

    @pytest.fixture
    def client(self) -> SlackClient:
        """Create a SlackClient instance."""
        return SlackClient("xoxb-1234567890-1234567890-abcdefghijklmnop")

    @pytest.fixture
    def poster(self, client: SlackClient) -> MessagePoster:
        """Create a MessagePoster instance."""
        return MessagePoster(client)

    @patch("src.slack_integration.slack_client.requests.post")
    def test_process_queued_messages_success(
        self, mock_post: Mock, poster: MessagePoster
    ) -> None:
        """Test successful queued message processing."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "ok": True,
            "channel": "C123456",
            "ts": "1234567890.123456",
        }
        mock_post.return_value = mock_response

        # Queue some messages
        poster.slack_client.queue_message(channel="C123456", text="Message 1")
        poster.slack_client.queue_message(channel="C123456", text="Message 2")

        result = poster.process_queued_messages()

        assert result["success"] is True
        assert result["successful_count"] == 2
        assert result["failed_count"] == 0
        assert result["queue_size"] == 0

    @patch("src.slack_integration.slack_client.requests.post")
    def test_process_queued_messages_empty_queue(
        self, mock_post: Mock, poster: MessagePoster
    ) -> None:
        """Test processing empty queue."""
        result = poster.process_queued_messages()

        assert result["success"] is True
        assert result["successful_count"] == 0
        assert result["failed_count"] == 0
        assert result["queue_size"] == 0
        mock_post.assert_not_called()

    @patch("src.slack_integration.slack_client.requests.post")
    def test_process_queued_messages_with_failures(
        self, mock_post: Mock, poster: MessagePoster
    ) -> None:
        """Test processing queue with some failures."""
        mock_response_success = MagicMock()
        mock_response_success.status_code = 200
        mock_response_success.json.return_value = {
            "ok": True,
            "channel": "C123456",
            "ts": "1234567890.123456",
        }

        mock_response_fail = MagicMock()
        mock_response_fail.status_code = 200
        mock_response_fail.json.return_value = {
            "ok": False,
            "error": "channel_not_found",
        }

        mock_post.side_effect = [mock_response_success, mock_response_fail]

        # Queue messages
        poster.slack_client.queue_message(channel="C123456", text="Message 1")
        poster.slack_client.queue_message(channel="C999999", text="Message 2")

        result = poster.process_queued_messages()

        assert result["success"] is True
        assert result["successful_count"] == 1
        assert result["failed_count"] == 1
