"""Unit tests for Alert Engine."""

import json
from datetime import datetime, timedelta
from pathlib import Path
from typing import List
from unittest.mock import MagicMock, patch

import pytest

from src.alerts import AlertEngine
from src.models import Alert, AlertSeverity, AlertType, Issue, IssueStatus, Sprint, SprintHealth
from src.state_manager import SprintStateManager


@pytest.fixture
def temp_state_dir(tmp_path):
    """Create temporary state directory."""
    state_dir = tmp_path / "state"
    state_dir.mkdir()
    return str(state_dir)


@pytest.fixture
def state_manager(temp_state_dir):
    """Create state manager instance."""
    return SprintStateManager(temp_state_dir)


@pytest.fixture
def alert_engine(state_manager):
    """Create alert engine instance."""
    return AlertEngine(state_manager)


@pytest.fixture
def sample_sprint():
    """Create sample sprint for testing."""
    from src.models import SprintState

    sprint = Sprint(
        id="SPRINT-1",
        name="Sprint 1",
        board_id="PROJ",
        state=SprintState.ACTIVE,
        start_date=datetime.utcnow() - timedelta(days=5),
        end_date=datetime.utcnow() + timedelta(days=2),
        goal="Complete core features",
        issues=[],
    )
    return sprint


@pytest.fixture
def sample_issues():
    """Create sample issues for testing."""
    issues = [
        Issue(
            key="PROJ-1",
            summary="Feature A",
            status=IssueStatus.IN_PROGRESS,
            assignee="alice",
            story_points=5,
            issue_type="Story",
            priority="High",
            labels=["blocked"],
            created_date=datetime.utcnow() - timedelta(days=10),
            updated_date=datetime.utcnow() - timedelta(hours=30),
            status_changed_date=datetime.utcnow() - timedelta(hours=30),
        ),
        Issue(
            key="PROJ-2",
            summary="Feature B",
            status=IssueStatus.TODO,
            assignee=None,
            story_points=8,
            issue_type="Story",
            priority="High",
            labels=[],
            created_date=datetime.utcnow() - timedelta(days=10),
            updated_date=datetime.utcnow() - timedelta(hours=50),
            status_changed_date=datetime.utcnow() - timedelta(hours=50),
        ),
        Issue(
            key="PROJ-3",
            summary="Feature C",
            status=IssueStatus.DONE,
            assignee="bob",
            story_points=3,
            issue_type="Story",
            priority="Medium",
            labels=[],
            created_date=datetime.utcnow() - timedelta(days=10),
            updated_date=datetime.utcnow() - timedelta(hours=5),
            status_changed_date=datetime.utcnow() - timedelta(hours=5),
        ),
    ]
    return issues


@pytest.fixture
def sample_health():
    """Create sample sprint health."""
    return SprintHealth(
        sprint_id="SPRINT-1",
        board_id="PROJ",
        health_score=65,
        classification="Yellow",
        completion_percentage=60.0,
        velocity_trend=5.0,
        blocked_issues_count=1,
        stagnant_issues_count=1,
        overdue_issues_count=0,
        unassigned_issues_count=1,
        team_workload_balance=0.8,
        scope_creep_percentage=15.0,
        spillover_risk="Medium",
        completion_probability=55.0,
    )


class TestAlertGeneration:
    """Test alert generation."""

    def test_generate_blocker_alerts(self, alert_engine, sample_sprint, sample_issues):
        """Test blocker alert generation."""
        sample_sprint.issues = sample_issues

        blockers = [
            {
                "issue_key": "PROJ-1",
                "issue_summary": "Feature A",
                "reason": "Blocked label",
                "severity": "High",
                "age_hours": 30,
                "assignee": "alice",
                "story_points": 5,
                "affected_issues": ["PROJ-2"],
            }
        ]

        alerts = alert_engine._generate_blocker_alerts(sample_sprint, blockers)

        assert len(alerts) == 1
        assert alerts[0].alert_type == AlertType.BLOCKED_ISSUE
        assert alerts[0].severity == AlertSeverity.HIGH
        assert alerts[0].issue_key == "PROJ-1"
        assert "PROJ-1" in alerts[0].message
        assert alerts[0].owner == "alice"
        assert alerts[0].affected_issues == ["PROJ-2"]

    def test_generate_health_alerts_critical(self, alert_engine, sample_sprint, sample_health):
        """Test health alert generation for critical health."""
        sample_health.health_score = 45
        sample_health.classification = "Red"

        alerts = alert_engine._generate_health_alerts(sample_sprint, sample_health)

        assert len(alerts) == 1
        assert alerts[0].alert_type == AlertType.HEALTH_DEGRADATION
        assert alerts[0].severity == AlertSeverity.HIGH
        assert "critical" in alerts[0].message.lower()

    def test_generate_health_alerts_healthy(self, alert_engine, sample_sprint, sample_health):
        """Test no health alert for healthy sprint."""
        sample_health.health_score = 85
        sample_health.classification = "Green"

        alerts = alert_engine._generate_health_alerts(sample_sprint, sample_health)

        assert len(alerts) == 0

    def test_generate_completion_probability_alerts_high_severity(
        self, alert_engine, sample_sprint
    ):
        """Test completion probability alert with high severity."""
        alerts = alert_engine._generate_completion_probability_alerts(sample_sprint, 35.0)

        assert len(alerts) == 1
        assert alerts[0].alert_type == AlertType.COMPLETION_PROBABILITY_LOW
        assert alerts[0].severity == AlertSeverity.HIGH
        assert "35" in alerts[0].message

    def test_generate_completion_probability_alerts_medium_severity(
        self, alert_engine, sample_sprint
    ):
        """Test completion probability alert with medium severity."""
        alerts = alert_engine._generate_completion_probability_alerts(sample_sprint, 55.0)

        assert len(alerts) == 1
        assert alerts[0].alert_type == AlertType.COMPLETION_PROBABILITY_LOW
        assert alerts[0].severity == AlertSeverity.MEDIUM
        assert "55" in alerts[0].message

    def test_generate_completion_probability_alerts_none(self, alert_engine, sample_sprint):
        """Test no completion probability alert for good probability."""
        alerts = alert_engine._generate_completion_probability_alerts(sample_sprint, 75.0)

        assert len(alerts) == 0

    def test_generate_scope_creep_alerts(self, alert_engine, sample_sprint, sample_health):
        """Test scope creep alert generation."""
        sample_health.scope_creep_percentage = 25.0
        sample_health.unassigned_issues_count = 2

        alerts = alert_engine._generate_scope_creep_alerts(sample_sprint, sample_health)

        assert len(alerts) == 1
        assert alerts[0].alert_type == AlertType.SCOPE_CREEP
        assert alerts[0].severity == AlertSeverity.MEDIUM
        assert "25" in alerts[0].message

    def test_generate_scope_creep_alerts_none(self, alert_engine, sample_sprint, sample_health):
        """Test no scope creep alert when below threshold."""
        sample_health.scope_creep_percentage = 10.0

        alerts = alert_engine._generate_scope_creep_alerts(sample_sprint, sample_health)

        assert len(alerts) == 0

    def test_generate_unassigned_alerts(self, alert_engine, sample_sprint, sample_issues):
        """Test unassigned critical issue alerts."""
        sample_sprint.issues = sample_issues

        alerts = alert_engine._generate_unassigned_alerts(sample_sprint)

        assert len(alerts) == 1
        assert alerts[0].alert_type == AlertType.UNASSIGNED_CRITICAL
        assert alerts[0].severity == AlertSeverity.CRITICAL
        assert alerts[0].issue_key == "PROJ-2"

    def test_generate_unassigned_alerts_low_points(self, alert_engine, sample_sprint):
        """Test no alert for unassigned low-point issues."""
        issue = Issue(
            key="PROJ-4",
            summary="Small task",
            status=IssueStatus.TODO,
            assignee=None,
            story_points=2,
            issue_type="Task",
            priority="Low",
            labels=[],
            created_date=datetime.utcnow(),
            updated_date=datetime.utcnow(),
            status_changed_date=datetime.utcnow(),
        )
        sample_sprint.issues = [issue]

        alerts = alert_engine._generate_unassigned_alerts(sample_sprint)

        assert len(alerts) == 0

    def test_generate_alerts_integration(
        self, alert_engine, sample_sprint, sample_issues, sample_health
    ):
        """Test full alert generation workflow."""
        sample_sprint.issues = sample_issues

        blockers = [
            {
                "issue_key": "PROJ-1",
                "issue_summary": "Feature A",
                "reason": "Blocked label",
                "severity": "High",
                "age_hours": 30,
                "assignee": "alice",
                "story_points": 5,
                "affected_issues": ["PROJ-2"],
            }
        ]

        alerts = alert_engine.generate_alerts(
            sample_sprint, sample_health, blockers, completion_probability=55.0
        )

        # Should have: 1 blocker + 1 health + 1 completion probability + 1 unassigned
        assert len(alerts) >= 3
        assert any(a.alert_type == AlertType.BLOCKED_ISSUE for a in alerts)
        assert any(a.alert_type == AlertType.COMPLETION_PROBABILITY_LOW for a in alerts)
        assert any(a.alert_type == AlertType.UNASSIGNED_CRITICAL for a in alerts)


class TestAlertDeduplication:
    """Test alert deduplication."""

    def test_deduplicate_alerts_no_duplicates(self, alert_engine, state_manager):
        """Test deduplication with no duplicates."""
        alert1 = Alert(
            alert_id="1",
            sprint_id="SPRINT-1",
            board_id="PROJ",
            alert_type=AlertType.BLOCKED_ISSUE,
            severity=AlertSeverity.HIGH,
            timestamp=datetime.utcnow(),
            issue_key="PROJ-1",
            message="Test alert 1",
            recommended_action="Action 1",
        )

        alert2 = Alert(
            alert_id="2",
            sprint_id="SPRINT-1",
            board_id="PROJ",
            alert_type=AlertType.BLOCKED_ISSUE,
            severity=AlertSeverity.HIGH,
            timestamp=datetime.utcnow(),
            issue_key="PROJ-2",
            message="Test alert 2",
            recommended_action="Action 2",
        )

        deduplicated = alert_engine._deduplicate_alerts("SPRINT-1", [alert1, alert2])

        assert len(deduplicated) == 2

    def test_deduplicate_alerts_with_duplicates(self, alert_engine, state_manager):
        """Test deduplication with duplicate alerts."""
        # Save first alert
        alert1 = Alert(
            alert_id="1",
            sprint_id="SPRINT-1",
            board_id="PROJ",
            alert_type=AlertType.BLOCKED_ISSUE,
            severity=AlertSeverity.HIGH,
            timestamp=datetime.utcnow() - timedelta(hours=1),
            issue_key="PROJ-1",
            message="Test alert 1",
            recommended_action="Action 1",
        )
        state_manager.save_alert(alert1)

        # Try to add duplicate
        alert2 = Alert(
            alert_id="2",
            sprint_id="SPRINT-1",
            board_id="PROJ",
            alert_type=AlertType.BLOCKED_ISSUE,
            severity=AlertSeverity.HIGH,
            timestamp=datetime.utcnow(),
            issue_key="PROJ-1",
            message="Test alert 1 (duplicate)",
            recommended_action="Action 1",
        )

        deduplicated = alert_engine._deduplicate_alerts("SPRINT-1", [alert2])

        assert len(deduplicated) == 0

    def test_is_duplicate_alert_same_type_and_issue(self, alert_engine):
        """Test duplicate detection for same type and issue."""
        alert1 = Alert(
            alert_id="1",
            sprint_id="SPRINT-1",
            board_id="PROJ",
            alert_type=AlertType.BLOCKED_ISSUE,
            severity=AlertSeverity.HIGH,
            timestamp=datetime.utcnow(),
            issue_key="PROJ-1",
            message="Test",
            recommended_action="Action",
        )

        alert2 = Alert(
            alert_id="2",
            sprint_id="SPRINT-1",
            board_id="PROJ",
            alert_type=AlertType.BLOCKED_ISSUE,
            severity=AlertSeverity.HIGH,
            timestamp=datetime.utcnow(),
            issue_key="PROJ-1",
            message="Test",
            recommended_action="Action",
        )

        assert alert_engine._is_duplicate_alert(alert1, alert2)

    def test_is_duplicate_alert_different_issue(self, alert_engine):
        """Test no duplicate for different issues."""
        alert1 = Alert(
            alert_id="1",
            sprint_id="SPRINT-1",
            board_id="PROJ",
            alert_type=AlertType.BLOCKED_ISSUE,
            severity=AlertSeverity.HIGH,
            timestamp=datetime.utcnow(),
            issue_key="PROJ-1",
            message="Test",
            recommended_action="Action",
        )

        alert2 = Alert(
            alert_id="2",
            sprint_id="SPRINT-1",
            board_id="PROJ",
            alert_type=AlertType.BLOCKED_ISSUE,
            severity=AlertSeverity.HIGH,
            timestamp=datetime.utcnow(),
            issue_key="PROJ-2",
            message="Test",
            recommended_action="Action",
        )

        assert not alert_engine._is_duplicate_alert(alert1, alert2)

    def test_is_duplicate_alert_different_type(self, alert_engine):
        """Test no duplicate for different alert types."""
        alert1 = Alert(
            alert_id="1",
            sprint_id="SPRINT-1",
            board_id="PROJ",
            alert_type=AlertType.BLOCKED_ISSUE,
            severity=AlertSeverity.HIGH,
            timestamp=datetime.utcnow(),
            issue_key="PROJ-1",
            message="Test",
            recommended_action="Action",
        )

        alert2 = Alert(
            alert_id="2",
            sprint_id="SPRINT-1",
            board_id="PROJ",
            alert_type=AlertType.HEALTH_DEGRADATION,
            severity=AlertSeverity.HIGH,
            timestamp=datetime.utcnow(),
            issue_key="PROJ-1",
            message="Test",
            recommended_action="Action",
        )

        assert not alert_engine._is_duplicate_alert(alert1, alert2)


class TestAlertResolution:
    """Test alert resolution notifications."""

    def test_generate_resolution_notification_blocker(self, alert_engine):
        """Test resolution notification for blocker."""
        alert = alert_engine.generate_resolution_notification(
            "SPRINT-1", "PROJ", "PROJ-1", AlertType.BLOCKED_ISSUE
        )

        assert alert is not None
        assert alert.alert_type == AlertType.BLOCKER_RESOLVED
        assert alert.severity == AlertSeverity.LOW
        assert alert.resolved
        assert alert.resolved_at is not None

    def test_generate_resolution_notification_health(self, alert_engine):
        """Test resolution notification for health improvement."""
        alert = alert_engine.generate_resolution_notification(
            "SPRINT-1", "PROJ", None, AlertType.HEALTH_DEGRADATION
        )

        assert alert is not None
        assert alert.alert_type == AlertType.HEALTH_IMPROVED
        assert alert.severity == AlertSeverity.LOW

    def test_generate_resolution_notification_unknown_type(self, alert_engine):
        """Test no resolution notification for unknown alert type."""
        alert = alert_engine.generate_resolution_notification(
            "SPRINT-1", "PROJ", "PROJ-1", AlertType.SCOPE_CREEP
        )

        assert alert is None


class TestAlertBatching:
    """Test alert batching."""

    def test_batch_alerts_single_batch(self, alert_engine):
        """Test batching alerts within time window."""
        now = datetime.utcnow()
        alerts = [
            Alert(
                alert_id=str(i),
                sprint_id="SPRINT-1",
                board_id="PROJ",
                alert_type=AlertType.BLOCKED_ISSUE,
                severity=AlertSeverity.HIGH,
                timestamp=now + timedelta(minutes=i),
                issue_key=f"PROJ-{i}",
                message=f"Alert {i}",
                recommended_action="Action",
            )
            for i in range(3)
        ]

        batches = alert_engine.batch_alerts(alerts, window_minutes=5)

        assert len(batches) == 1
        assert len(batches[0]) == 3

    def test_batch_alerts_multiple_batches(self, alert_engine):
        """Test batching alerts across multiple time windows."""
        now = datetime.utcnow()
        alerts = [
            Alert(
                alert_id="1",
                sprint_id="SPRINT-1",
                board_id="PROJ",
                alert_type=AlertType.BLOCKED_ISSUE,
                severity=AlertSeverity.HIGH,
                timestamp=now,
                issue_key="PROJ-1",
                message="Alert 1",
                recommended_action="Action",
            ),
            Alert(
                alert_id="2",
                sprint_id="SPRINT-1",
                board_id="PROJ",
                alert_type=AlertType.BLOCKED_ISSUE,
                severity=AlertSeverity.HIGH,
                timestamp=now + timedelta(minutes=10),
                issue_key="PROJ-2",
                message="Alert 2",
                recommended_action="Action",
            ),
        ]

        batches = alert_engine.batch_alerts(alerts, window_minutes=5)

        assert len(batches) == 2
        assert len(batches[0]) == 1
        assert len(batches[1]) == 1

    def test_batch_alerts_empty(self, alert_engine):
        """Test batching empty alert list."""
        batches = alert_engine.batch_alerts([])

        assert len(batches) == 0


class TestAlertSummary:
    """Test alert summary generation."""

    def test_get_alert_summary_empty(self, alert_engine):
        """Test summary for empty alert list."""
        summary = alert_engine.get_alert_summary([])

        assert summary["total_alerts"] == 0
        assert summary["critical_count"] == 0
        assert summary["high_count"] == 0
        assert summary["medium_count"] == 0
        assert summary["low_count"] == 0

    def test_get_alert_summary_with_alerts(self, alert_engine):
        """Test summary with various alerts."""
        alerts = [
            Alert(
                alert_id="1",
                sprint_id="SPRINT-1",
                board_id="PROJ",
                alert_type=AlertType.BLOCKED_ISSUE,
                severity=AlertSeverity.CRITICAL,
                timestamp=datetime.utcnow(),
                issue_key="PROJ-1",
                message="Alert 1",
                recommended_action="Action",
            ),
            Alert(
                alert_id="2",
                sprint_id="SPRINT-1",
                board_id="PROJ",
                alert_type=AlertType.BLOCKED_ISSUE,
                severity=AlertSeverity.HIGH,
                timestamp=datetime.utcnow(),
                issue_key="PROJ-2",
                message="Alert 2",
                recommended_action="Action",
            ),
            Alert(
                alert_id="3",
                sprint_id="SPRINT-1",
                board_id="PROJ",
                alert_type=AlertType.HEALTH_DEGRADATION,
                severity=AlertSeverity.MEDIUM,
                timestamp=datetime.utcnow(),
                issue_key=None,
                message="Alert 3",
                recommended_action="Action",
            ),
        ]

        summary = alert_engine.get_alert_summary(alerts)

        assert summary["total_alerts"] == 3
        assert summary["critical_count"] == 1
        assert summary["high_count"] == 1
        assert summary["medium_count"] == 1
        assert summary["low_count"] == 0
        assert len(summary["by_type"]) == 2


class TestSeverityMapping:
    """Test severity mapping."""

    def test_map_blocker_severity_critical(self, alert_engine):
        """Test mapping critical blocker severity."""
        severity = alert_engine._map_blocker_severity_to_alert("Critical")
        assert severity == AlertSeverity.CRITICAL

    def test_map_blocker_severity_high(self, alert_engine):
        """Test mapping high blocker severity."""
        severity = alert_engine._map_blocker_severity_to_alert("High")
        assert severity == AlertSeverity.HIGH

    def test_map_blocker_severity_medium(self, alert_engine):
        """Test mapping medium blocker severity."""
        severity = alert_engine._map_blocker_severity_to_alert("Medium")
        assert severity == AlertSeverity.MEDIUM

    def test_map_blocker_severity_unknown(self, alert_engine):
        """Test mapping unknown blocker severity defaults to medium."""
        severity = alert_engine._map_blocker_severity_to_alert("Unknown")
        assert severity == AlertSeverity.MEDIUM
