"""Tests for data models."""

from datetime import datetime, timedelta

import pytest

from src.models import (
    Alert,
    AlertSeverity,
    AlertType,
    Issue,
    IssuePriority,
    IssueStatus,
    IssueType,
    Sprint,
    SprintHealth,
    SprintState,
)


class TestIssue:
    """Test Issue model."""

    def test_issue_creation(self):
        """Test creating an issue."""
        issue = Issue(
            key="TEST-1",
            summary="Test issue",
            status=IssueStatus.IN_PROGRESS,
            assignee="john.doe",
            story_points=5,
            issue_type=IssueType.STORY,
            priority=IssuePriority.HIGH,
            labels=["backend"],
            created_date=datetime.utcnow(),
            updated_date=datetime.utcnow(),
            status_changed_date=datetime.utcnow(),
        )
        assert issue.key == "TEST-1"
        assert issue.story_points == 5
        assert issue.assignee == "john.doe"

    def test_issue_is_done(self):
        """Test is_done method."""
        done_issue = Issue(
            key="TEST-1",
            summary="Done issue",
            status=IssueStatus.DONE,
            issue_type=IssueType.STORY,
            created_date=datetime.utcnow(),
            updated_date=datetime.utcnow(),
            status_changed_date=datetime.utcnow(),
        )
        assert done_issue.is_done() is True

        in_progress_issue = Issue(
            key="TEST-2",
            summary="In progress issue",
            status=IssueStatus.IN_PROGRESS,
            issue_type=IssueType.STORY,
            created_date=datetime.utcnow(),
            updated_date=datetime.utcnow(),
            status_changed_date=datetime.utcnow(),
        )
        assert in_progress_issue.is_done() is False

    def test_issue_is_blocked(self):
        """Test is_blocked method."""
        blocked_issue = Issue(
            key="TEST-1",
            summary="Blocked issue",
            status=IssueStatus.BLOCKED,
            issue_type=IssueType.STORY,
            created_date=datetime.utcnow(),
            updated_date=datetime.utcnow(),
            status_changed_date=datetime.utcnow(),
        )
        assert blocked_issue.is_blocked() is True

        labeled_blocked = Issue(
            key="TEST-2",
            summary="Labeled blocked",
            status=IssueStatus.IN_PROGRESS,
            issue_type=IssueType.STORY,
            labels=["blocked"],
            created_date=datetime.utcnow(),
            updated_date=datetime.utcnow(),
            status_changed_date=datetime.utcnow(),
        )
        assert labeled_blocked.is_blocked() is True

    def test_issue_is_stagnant(self):
        """Test is_stagnant method."""
        stagnant_issue = Issue(
            key="TEST-1",
            summary="Stagnant issue",
            status=IssueStatus.IN_PROGRESS,
            issue_type=IssueType.STORY,
            created_date=datetime.utcnow(),
            updated_date=datetime.utcnow() - timedelta(hours=50),
            status_changed_date=datetime.utcnow() - timedelta(hours=50),
        )
        assert stagnant_issue.is_stagnant(threshold_hours=48) is True

        fresh_issue = Issue(
            key="TEST-2",
            summary="Fresh issue",
            status=IssueStatus.IN_PROGRESS,
            issue_type=IssueType.STORY,
            created_date=datetime.utcnow(),
            updated_date=datetime.utcnow() - timedelta(hours=1),
            status_changed_date=datetime.utcnow() - timedelta(hours=1),
        )
        assert fresh_issue.is_stagnant(threshold_hours=48) is False

    def test_issue_age_in_status(self):
        """Test age_in_status method."""
        issue = Issue(
            key="TEST-1",
            summary="Test issue",
            status=IssueStatus.IN_PROGRESS,
            issue_type=IssueType.STORY,
            created_date=datetime.utcnow(),
            updated_date=datetime.utcnow(),
            status_changed_date=datetime.utcnow() - timedelta(hours=5),
        )
        age = issue.age_in_status()
        assert 4 <= age <= 6  # Allow 1 hour margin for test execution


class TestSprint:
    """Test Sprint model."""

    def test_sprint_creation(self):
        """Test creating a sprint."""
        sprint = Sprint(
            id="1",
            name="Sprint 1",
            board_id="TEST",
            start_date=datetime.utcnow() - timedelta(days=7),
            end_date=datetime.utcnow() + timedelta(days=7),
            state=SprintState.ACTIVE,
        )
        assert sprint.id == "1"
        assert sprint.name == "Sprint 1"
        assert sprint.is_active() is True

    def test_sprint_is_active(self):
        """Test is_active method."""
        active_sprint = Sprint(
            id="1",
            name="Active Sprint",
            board_id="TEST",
            start_date=datetime.utcnow() - timedelta(days=1),
            end_date=datetime.utcnow() + timedelta(days=1),
            state=SprintState.ACTIVE,
        )
        assert active_sprint.is_active() is True

        future_sprint = Sprint(
            id="2",
            name="Future Sprint",
            board_id="TEST",
            start_date=datetime.utcnow() + timedelta(days=1),
            end_date=datetime.utcnow() + timedelta(days=8),
            state=SprintState.FUTURE,
        )
        assert future_sprint.is_active() is False

    def test_sprint_days_remaining(self):
        """Test days_remaining method."""
        sprint = Sprint(
            id="1",
            name="Sprint",
            board_id="TEST",
            start_date=datetime.utcnow() - timedelta(days=1),
            end_date=datetime.utcnow() + timedelta(days=5),
            state=SprintState.ACTIVE,
        )
        days = sprint.days_remaining()
        assert 4 <= days <= 6  # Allow margin for test execution

    def test_sprint_story_points(self):
        """Test story points calculation."""
        issue1 = Issue(
            key="TEST-1",
            summary="Issue 1",
            status=IssueStatus.DONE,
            story_points=5,
            issue_type=IssueType.STORY,
            created_date=datetime.utcnow(),
            updated_date=datetime.utcnow(),
            status_changed_date=datetime.utcnow(),
        )
        issue2 = Issue(
            key="TEST-2",
            summary="Issue 2",
            status=IssueStatus.IN_PROGRESS,
            story_points=3,
            issue_type=IssueType.STORY,
            created_date=datetime.utcnow(),
            updated_date=datetime.utcnow(),
            status_changed_date=datetime.utcnow(),
        )
        sprint = Sprint(
            id="1",
            name="Sprint",
            board_id="TEST",
            start_date=datetime.utcnow(),
            end_date=datetime.utcnow() + timedelta(days=14),
            state=SprintState.ACTIVE,
            issues=[issue1, issue2],
        )
        assert sprint.total_story_points() == 8
        assert sprint.completed_story_points() == 5
        assert sprint.in_progress_story_points() == 3

    def test_sprint_completion_percentage(self):
        """Test completion percentage calculation."""
        issue1 = Issue(
            key="TEST-1",
            summary="Done",
            status=IssueStatus.DONE,
            story_points=5,
            issue_type=IssueType.STORY,
            created_date=datetime.utcnow(),
            updated_date=datetime.utcnow(),
            status_changed_date=datetime.utcnow(),
        )
        issue2 = Issue(
            key="TEST-2",
            summary="In Progress",
            status=IssueStatus.IN_PROGRESS,
            story_points=5,
            issue_type=IssueType.STORY,
            created_date=datetime.utcnow(),
            updated_date=datetime.utcnow(),
            status_changed_date=datetime.utcnow(),
        )
        sprint = Sprint(
            id="1",
            name="Sprint",
            board_id="TEST",
            start_date=datetime.utcnow(),
            end_date=datetime.utcnow() + timedelta(days=14),
            state=SprintState.ACTIVE,
            issues=[issue1, issue2],
        )
        assert sprint.completion_percentage() == 50.0

    def test_sprint_get_blocked_issues(self):
        """Test get_blocked_issues method."""
        blocked = Issue(
            key="TEST-1",
            summary="Blocked",
            status=IssueStatus.BLOCKED,
            issue_type=IssueType.STORY,
            created_date=datetime.utcnow(),
            updated_date=datetime.utcnow(),
            status_changed_date=datetime.utcnow(),
        )
        in_progress = Issue(
            key="TEST-2",
            summary="In Progress",
            status=IssueStatus.IN_PROGRESS,
            issue_type=IssueType.STORY,
            created_date=datetime.utcnow(),
            updated_date=datetime.utcnow(),
            status_changed_date=datetime.utcnow(),
        )
        sprint = Sprint(
            id="1",
            name="Sprint",
            board_id="TEST",
            start_date=datetime.utcnow(),
            end_date=datetime.utcnow() + timedelta(days=14),
            state=SprintState.ACTIVE,
            issues=[blocked, in_progress],
        )
        blocked_issues = sprint.get_blocked_issues()
        assert len(blocked_issues) == 1
        assert blocked_issues[0].key == "TEST-1"


class TestSprintHealth:
    """Test SprintHealth model."""

    def test_sprint_health_creation(self):
        """Test creating sprint health."""
        health = SprintHealth(
            sprint_id="1",
            board_id="TEST",
            health_score=80,
            classification="Green",
            completion_percentage=75.0,
        )
        assert health.sprint_id == "1"
        assert health.health_score == 80
        assert health.is_healthy() is True

    def test_sprint_health_classification(self):
        """Test health classification."""
        healthy = SprintHealth(
            sprint_id="1",
            board_id="TEST",
            health_score=80,
            classification="Green",
            completion_percentage=80.0,
        )
        assert healthy.is_healthy() is True
        assert healthy.is_at_risk() is False

        at_risk = SprintHealth(
            sprint_id="2",
            board_id="TEST",
            health_score=70,
            classification="Yellow",
            completion_percentage=70.0,
        )
        assert at_risk.is_healthy() is False
        assert at_risk.is_at_risk() is False

        critical = SprintHealth(
            sprint_id="3",
            board_id="TEST",
            health_score=40,
            classification="Red",
            completion_percentage=40.0,
        )
        assert critical.is_at_risk() is True
        assert critical.is_critical() is True


class TestAlert:
    """Test Alert model."""

    def test_alert_creation(self):
        """Test creating an alert."""
        alert = Alert(
            alert_id="alert-1",
            sprint_id="1",
            board_id="TEST",
            alert_type=AlertType.BLOCKED_ISSUE,
            severity=AlertSeverity.HIGH,
            issue_key="TEST-1",
            message="Issue blocked",
            recommended_action="Investigate",
        )
        assert alert.alert_id == "alert-1"
        assert alert.is_high_priority() is True

    def test_alert_severity_levels(self):
        """Test alert severity levels."""
        critical = Alert(
            alert_id="alert-1",
            sprint_id="1",
            board_id="TEST",
            alert_type=AlertType.BLOCKED_ISSUE,
            severity=AlertSeverity.CRITICAL,
            message="Critical",
            recommended_action="Act now",
        )
        assert critical.is_critical() is True
        assert critical.is_high_priority() is True

        low = Alert(
            alert_id="alert-2",
            sprint_id="1",
            board_id="TEST",
            alert_type=AlertType.STAGNANT_ISSUE,
            severity=AlertSeverity.LOW,
            message="Low priority",
            recommended_action="Monitor",
        )
        assert low.is_critical() is False
        assert low.is_high_priority() is False

    def test_alert_age_in_hours(self):
        """Test alert age calculation."""
        alert = Alert(
            alert_id="alert-1",
            sprint_id="1",
            board_id="TEST",
            alert_type=AlertType.BLOCKED_ISSUE,
            severity=AlertSeverity.HIGH,
            message="Test",
            recommended_action="Test",
            timestamp=datetime.utcnow() - timedelta(hours=2),
        )
        age = alert.age_in_hours()
        assert 1 <= age <= 3  # Allow margin

    def test_alert_is_recent(self):
        """Test is_recent method."""
        recent = Alert(
            alert_id="alert-1",
            sprint_id="1",
            board_id="TEST",
            alert_type=AlertType.BLOCKED_ISSUE,
            severity=AlertSeverity.HIGH,
            message="Recent",
            recommended_action="Test",
            timestamp=datetime.utcnow() - timedelta(hours=1),
        )
        assert recent.is_recent(threshold_hours=4) is True

        old = Alert(
            alert_id="alert-2",
            sprint_id="1",
            board_id="TEST",
            alert_type=AlertType.BLOCKED_ISSUE,
            severity=AlertSeverity.HIGH,
            message="Old",
            recommended_action="Test",
            timestamp=datetime.utcnow() - timedelta(hours=5),
        )
        assert old.is_recent(threshold_hours=4) is False
