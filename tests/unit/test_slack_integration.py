"""Unit tests for Slack integration orchestrator."""

import tempfile
from datetime import datetime
from unittest.mock import MagicMock, Mock, patch

import pytest

from src.models import Alert, AlertSeverity, AlertType, DailySummary, Retrospective
from src.slack_integration import SlackIntegration, SlackRateLimitError


class TestSlackIntegrationInitialization:
    """Test SlackIntegration initialization."""

    def test_init_with_token(self) -> None:
        """Test initialization with token."""
        integration = SlackIntegration("xoxb-1234567890-1234567890-abcdefghijklmnop")

        assert integration.slack_client is not None
        assert integration.message_poster is not None
        assert integration.message_queue is not None

    def test_init_with_persistence_dir(self) -> None:
        """Test initialization with persistence directory."""
        with tempfile.TemporaryDirectory() as tmpdir:
            integration = SlackIntegration(
                "xoxb-1234567890-1234567890-abcdefghijklmnop",
                persistence_dir=tmpdir,
            )

            assert integration.message_queue.persistence_dir == tmpdir

    def test_init_with_on_call_members(self) -> None:
        """Test initialization with on-call members."""
        on_call = ["U123456", "U789012"]
        integration = SlackIntegration(
            "xoxb-1234567890-1234567890-abcdefghijklmnop",
            on_call_members=on_call,
        )

        assert integration.slack_client.on_call_members == on_call


class TestSlackIntegrationDailyStandup:
    """Test daily standup posting."""

    @pytest.fixture
    def integration(self) -> SlackIntegration:
        """Create a SlackIntegration instance."""
        return SlackIntegration("xoxb-1234567890-1234567890-abcdefghijklmnop")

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
            completed_today=["ISSUE-1"],
            in_progress=["ISSUE-2"],
            blockers=["ISSUE-3"],
            stale_issues=[],
            overloaded_engineers=[],
            top_risks=["ISSUE-4"],
            at_risk_issues=["ISSUE-4"],
            recommended_focus=["Focus on blockers"],
            completion_probability=65.0,
            spillover_risk="Medium",
            jira_board_url="https://jira.example.com/board/1",
            metrics={},
        )

    @patch("src.slack_integration.slack_client.requests.post")
    def test_post_daily_standup_success(
        self, mock_post: Mock, integration: SlackIntegration, summary: DailySummary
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

        result = integration.post_daily_standup(channel="C123456", summary=summary)

        assert result["success"] is True

    @patch("src.slack_integration.slack_client.requests.post")
    def test_post_daily_standup_rate_limited(
        self, mock_post: Mock, integration: SlackIntegration, summary: DailySummary
    ) -> None:
        """Test daily standup posting with rate limiting."""
        mock_response = MagicMock()
        mock_response.status_code = 429
        mock_response.headers = {"Retry-After": "5"}
        mock_post.return_value = mock_response

        result = integration.post_daily_standup(channel="C123456", summary=summary)

        assert result["success"] is False
        assert result["queued"] is True
        assert integration.message_queue.size() == 1


class TestSlackIntegrationAlert:
    """Test alert posting."""

    @pytest.fixture
    def integration(self) -> SlackIntegration:
        """Create a SlackIntegration instance."""
        return SlackIntegration("xoxb-1234567890-1234567890-abcdefghijklmnop")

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
        self, mock_post: Mock, integration: SlackIntegration, alert: Alert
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

        result = integration.post_alert(channel="C123456", alert=alert)

        assert result["success"] is True

    @patch("src.slack_integration.slack_client.requests.post")
    def test_post_alert_rate_limited(
        self, mock_post: Mock, integration: SlackIntegration, alert: Alert
    ) -> None:
        """Test alert posting with rate limiting."""
        mock_response = MagicMock()
        mock_response.status_code = 429
        mock_response.headers = {"Retry-After": "5"}
        mock_post.return_value = mock_response

        result = integration.post_alert(channel="C123456", alert=alert)

        assert result["success"] is False
        assert result["queued"] is True
        assert integration.message_queue.size() == 1

    @patch("src.slack_integration.slack_client.requests.post")
    def test_post_alert_with_on_call_mention(
        self, mock_post: Mock, integration: SlackIntegration
    ) -> None:
        """Test alert posting with on-call mention."""
        integration.set_on_call_members(["U123456", "U789012"])

        critical_alert = Alert(
            alert_id="ALERT-1",
            sprint_id="SPRINT-1",
            board_id="BOARD-1",
            alert_type=AlertType.BLOCKED_ISSUE,
            severity=AlertSeverity.CRITICAL,
            timestamp=datetime.utcnow(),
            issue_key="ISSUE-1",
            message="Critical issue",
            recommended_action="Resolve immediately",
            affected_issues=[],
        )

        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "ok": True,
            "channel": "C123456",
            "ts": "1234567890.123456",
        }
        mock_post.return_value = mock_response

        result = integration.post_alert(
            channel="C123456",
            alert=critical_alert,
            mention_on_call=True,
        )

        assert result["success"] is True


class TestSlackIntegrationAlertBatch:
    """Test alert batch posting."""

    @pytest.fixture
    def integration(self) -> SlackIntegration:
        """Create a SlackIntegration instance."""
        return SlackIntegration("xoxb-1234567890-1234567890-abcdefghijklmnop")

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
        self, mock_post: Mock, integration: SlackIntegration, alerts: list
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

        result = integration.post_alert_batch(channel="C123456", alerts=alerts)

        assert result["success"] is True

    @patch("src.slack_integration.slack_client.requests.post")
    def test_post_alert_batch_empty(self, mock_post: Mock, integration: SlackIntegration) -> None:
        """Test posting empty alert batch."""
        result = integration.post_alert_batch(channel="C123456", alerts=[])

        assert result["success"] is False
        mock_post.assert_not_called()


class TestSlackIntegrationRetrospective:
    """Test retrospective posting."""

    @pytest.fixture
    def integration(self) -> SlackIntegration:
        """Create a SlackIntegration instance."""
        return SlackIntegration("xoxb-1234567890-1234567890-abcdefghijklmnop")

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
        self, mock_post: Mock, integration: SlackIntegration, retrospective: Retrospective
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

        result = integration.post_retrospective(channel="C123456", retrospective=retrospective)

        assert result["success"] is True


class TestSlackIntegrationQueueProcessing:
    """Test queue processing."""

    @pytest.fixture
    def integration(self) -> SlackIntegration:
        """Create a SlackIntegration instance."""
        return SlackIntegration("xoxb-1234567890-1234567890-abcdefghijklmnop")

    @patch("src.slack_integration.slack_client.requests.post")
    def test_process_queued_messages_success(
        self, mock_post: Mock, integration: SlackIntegration
    ) -> None:
        """Test successful queue processing."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "ok": True,
            "channel": "C123456",
            "ts": "1234567890.123456",
        }
        mock_post.return_value = mock_response

        # Queue some messages
        integration.message_queue.enqueue(channel="C123456", text="Message 1")
        integration.message_queue.enqueue(channel="C123456", text="Message 2")

        result = integration.process_queued_messages()

        assert result["success"] is True
        assert result["successful_count"] == 2

    def test_process_queued_messages_empty_queue(self, integration: SlackIntegration) -> None:
        """Test processing empty queue."""
        result = integration.process_queued_messages()

        assert result["success"] is True
        assert result["successful_count"] == 0


class TestSlackIntegrationRateLimiting:
    """Test rate limiting."""

    @pytest.fixture
    def integration(self) -> SlackIntegration:
        """Create a SlackIntegration instance."""
        return SlackIntegration("xoxb-1234567890-1234567890-abcdefghijklmnop")

    def test_is_rate_limited_false_initially(self, integration: SlackIntegration) -> None:
        """Test that rate limiting is false initially."""
        assert integration._is_rate_limited() is False

    def test_set_rate_limit(self, integration: SlackIntegration) -> None:
        """Test setting rate limit."""
        integration._set_rate_limit(seconds=60)

        assert integration._is_rate_limited() is True
        assert integration.rate_limit_until is not None

    def test_rate_limit_expires(self, integration: SlackIntegration) -> None:
        """Test that rate limit expires."""
        integration._set_rate_limit(seconds=0)

        # Rate limit should expire immediately
        assert integration._is_rate_limited() is False


class TestSlackIntegrationQueueStatus:
    """Test queue status."""

    @pytest.fixture
    def integration(self) -> SlackIntegration:
        """Create a SlackIntegration instance."""
        return SlackIntegration("xoxb-1234567890-1234567890-abcdefghijklmnop")

    def test_get_queue_status_empty(self, integration: SlackIntegration) -> None:
        """Test getting queue status when empty."""
        status = integration.get_queue_status()

        assert status["queue_size"] == 0
        assert status["is_empty"] is True
        assert status["is_rate_limited"] is False

    def test_get_queue_status_with_messages(self, integration: SlackIntegration) -> None:
        """Test getting queue status with messages."""
        integration.message_queue.enqueue(channel="C123456", text="Message 1")
        integration.message_queue.enqueue(channel="C123456", text="Message 2")

        status = integration.get_queue_status()

        assert status["queue_size"] == 2
        assert status["is_empty"] is False

    def test_get_queue_status_rate_limited(self, integration: SlackIntegration) -> None:
        """Test getting queue status when rate limited."""
        integration._set_rate_limit(seconds=60)

        status = integration.get_queue_status()

        assert status["is_rate_limited"] is True
        assert status["rate_limit_until"] is not None


class TestSlackIntegrationOnCallMembers:
    """Test on-call members management."""

    @pytest.fixture
    def integration(self) -> SlackIntegration:
        """Create a SlackIntegration instance."""
        return SlackIntegration("xoxb-1234567890-1234567890-abcdefghijklmnop")

    def test_set_on_call_members(self, integration: SlackIntegration) -> None:
        """Test setting on-call members."""
        user_ids = ["U123456", "U789012"]
        integration.set_on_call_members(user_ids)

        assert integration.slack_client.on_call_members == user_ids

    def test_set_on_call_members_empty(self, integration: SlackIntegration) -> None:
        """Test setting empty on-call members."""
        integration.set_on_call_members([])

        assert integration.slack_client.on_call_members == []


class TestSlackIntegrationTokenValidation:
    """Test token validation."""

    @pytest.fixture
    def integration(self) -> SlackIntegration:
        """Create a SlackIntegration instance."""
        return SlackIntegration("xoxb-1234567890-1234567890-abcdefghijklmnop")

    @patch("src.slack_integration.slack_client.requests.get")
    def test_validate_token_success(self, mock_get: Mock, integration: SlackIntegration) -> None:
        """Test successful token validation."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "ok": True,
            "user_id": "U123456",
            "team_id": "T123456",
        }
        mock_get.return_value = mock_response

        result = integration.validate_token()

        assert result is True

    @patch("src.slack_integration.slack_client.requests.get")
    def test_validate_token_failure(self, mock_get: Mock, integration: SlackIntegration) -> None:
        """Test failed token validation."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "ok": False,
            "error": "invalid_auth",
        }
        mock_get.return_value = mock_response

        result = integration.validate_token()

        assert result is False
