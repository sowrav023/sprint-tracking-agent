"""Tests for health calculator."""

from datetime import datetime, timedelta

import pytest

from src.analysis.health_calculator import HealthCalculator
from src.models import Issue, IssueStatus, Sprint, SprintState


class TestHealthCalculatorInitialization:
    """Test health calculator initialization."""

    def test_health_calculator_creation(self):
        """Test creating a health calculator."""
        calc = HealthCalculator()
        assert calc.historical_velocity == 0.0

    def test_health_calculator_with_velocity(self):
        """Test creating calculator with historical velocity."""
        calc = HealthCalculator(historical_velocity=20.0)
        assert calc.historical_velocity == 20.0


class TestCompletionPercentage:
    """Test completion percentage calculation."""

    def test_completion_percentage_all_done(self):
        """Test completion percentage when all issues are done."""
        calc = HealthCalculator()

        issue1 = Issue(
            key="TEST-1",
            summary="Done 1",
            status=IssueStatus.DONE,
            story_points=5,
            issue_type="Story",
            created_date=datetime.utcnow(),
            updated_date=datetime.utcnow(),
            status_changed_date=datetime.utcnow(),
        )

        issue2 = Issue(
            key="TEST-2",
            summary="Done 2",
            status=IssueStatus.DONE,
            story_points=5,
            issue_type="Story",
            created_date=datetime.utcnow(),
            updated_date=datetime.utcnow(),
            status_changed_date=datetime.utcnow(),
        )

        sprint = Sprint(
            id="1",
            name="Sprint 1",
            board_id="TEST",
            start_date=datetime.utcnow(),
            end_date=datetime.utcnow() + timedelta(days=14),
            state=SprintState.ACTIVE,
            issues=[issue1, issue2],
        )

        pct = calc._calculate_completion_percentage(sprint)
        assert pct == 100.0

    def test_completion_percentage_half_done(self):
        """Test completion percentage when half are done."""
        calc = HealthCalculator()

        issue1 = Issue(
            key="TEST-1",
            summary="Done",
            status=IssueStatus.DONE,
            story_points=5,
            issue_type="Story",
            created_date=datetime.utcnow(),
            updated_date=datetime.utcnow(),
            status_changed_date=datetime.utcnow(),
        )

        issue2 = Issue(
            key="TEST-2",
            summary="In Progress",
            status=IssueStatus.IN_PROGRESS,
            story_points=5,
            issue_type="Story",
            created_date=datetime.utcnow(),
            updated_date=datetime.utcnow(),
            status_changed_date=datetime.utcnow(),
        )

        sprint = Sprint(
            id="1",
            name="Sprint 1",
            board_id="TEST",
            start_date=datetime.utcnow(),
            end_date=datetime.utcnow() + timedelta(days=14),
            state=SprintState.ACTIVE,
            issues=[issue1, issue2],
        )

        pct = calc._calculate_completion_percentage(sprint)
        assert pct == 50.0

    def test_completion_percentage_empty_sprint(self):
        """Test completion percentage for empty sprint."""
        calc = HealthCalculator()

        sprint = Sprint(
            id="1",
            name="Sprint 1",
            board_id="TEST",
            start_date=datetime.utcnow(),
            end_date=datetime.utcnow() + timedelta(days=14),
            state=SprintState.ACTIVE,
            issues=[],
        )

        pct = calc._calculate_completion_percentage(sprint)
        assert pct == 0.0


class TestVelocityTrend:
    """Test velocity trend calculation."""

    def test_velocity_trend_positive(self):
        """Test positive velocity trend."""
        calc = HealthCalculator(historical_velocity=10.0)

        issue = Issue(
            key="TEST-1",
            summary="Done",
            status=IssueStatus.DONE,
            story_points=15,
            issue_type="Story",
            created_date=datetime.utcnow(),
            updated_date=datetime.utcnow(),
            status_changed_date=datetime.utcnow(),
        )

        sprint = Sprint(
            id="1",
            name="Sprint 1",
            board_id="TEST",
            start_date=datetime.utcnow(),
            end_date=datetime.utcnow() + timedelta(days=14),
            state=SprintState.ACTIVE,
            issues=[issue],
        )

        trend = calc._calculate_velocity_trend(sprint)
        assert trend == 50.0  # (15 - 10) / 10 * 100

    def test_velocity_trend_negative(self):
        """Test negative velocity trend."""
        calc = HealthCalculator(historical_velocity=20.0)

        issue = Issue(
            key="TEST-1",
            summary="Done",
            status=IssueStatus.DONE,
            story_points=10,
            issue_type="Story",
            created_date=datetime.utcnow(),
            updated_date=datetime.utcnow(),
            status_changed_date=datetime.utcnow(),
        )

        sprint = Sprint(
            id="1",
            name="Sprint 1",
            board_id="TEST",
            start_date=datetime.utcnow(),
            end_date=datetime.utcnow() + timedelta(days=14),
            state=SprintState.ACTIVE,
            issues=[issue],
        )

        trend = calc._calculate_velocity_trend(sprint)
        assert trend == -50.0  # (10 - 20) / 20 * 100


class TestWorkloadBalance:
    """Test workload balance calculation."""

    def test_workload_balance_perfectly_balanced(self):
        """Test perfectly balanced workload."""
        calc = HealthCalculator()

        issue1 = Issue(
            key="TEST-1",
            summary="Issue 1",
            status=IssueStatus.IN_PROGRESS,
            assignee="john",
            story_points=5,
            issue_type="Story",
            created_date=datetime.utcnow(),
            updated_date=datetime.utcnow(),
            status_changed_date=datetime.utcnow(),
        )

        issue2 = Issue(
            key="TEST-2",
            summary="Issue 2",
            status=IssueStatus.IN_PROGRESS,
            assignee="jane",
            story_points=5,
            issue_type="Story",
            created_date=datetime.utcnow(),
            updated_date=datetime.utcnow(),
            status_changed_date=datetime.utcnow(),
        )

        sprint = Sprint(
            id="1",
            name="Sprint 1",
            board_id="TEST",
            start_date=datetime.utcnow(),
            end_date=datetime.utcnow() + timedelta(days=14),
            state=SprintState.ACTIVE,
            issues=[issue1, issue2],
        )

        balance = calc._calculate_workload_balance(sprint)
        assert balance == 1.0

    def test_workload_balance_imbalanced(self):
        """Test imbalanced workload."""
        calc = HealthCalculator()

        issue1 = Issue(
            key="TEST-1",
            summary="Issue 1",
            status=IssueStatus.IN_PROGRESS,
            assignee="john",
            story_points=20,
            issue_type="Story",
            created_date=datetime.utcnow(),
            updated_date=datetime.utcnow(),
            status_changed_date=datetime.utcnow(),
        )

        issue2 = Issue(
            key="TEST-2",
            summary="Issue 2",
            status=IssueStatus.IN_PROGRESS,
            assignee="jane",
            story_points=1,
            issue_type="Story",
            created_date=datetime.utcnow(),
            updated_date=datetime.utcnow(),
            status_changed_date=datetime.utcnow(),
        )

        sprint = Sprint(
            id="1",
            name="Sprint 1",
            board_id="TEST",
            start_date=datetime.utcnow(),
            end_date=datetime.utcnow() + timedelta(days=14),
            state=SprintState.ACTIVE,
            issues=[issue1, issue2],
        )

        balance = calc._calculate_workload_balance(sprint)
        assert balance < 1.0


class TestHealthClassification:
    """Test health classification."""

    def test_classify_health_green(self):
        """Test green health classification."""
        calc = HealthCalculator()
        assert calc._classify_health(80) == "Green"
        assert calc._classify_health(100) == "Green"

    def test_classify_health_yellow(self):
        """Test yellow health classification."""
        calc = HealthCalculator()
        assert calc._classify_health(75) == "Yellow"
        assert calc._classify_health(70) == "Yellow"
        assert calc._classify_health(65) == "Yellow"

    def test_classify_health_red(self):
        """Test red health classification."""
        calc = HealthCalculator()
        assert calc._classify_health(64) == "Red"
        assert calc._classify_health(50) == "Red"
        assert calc._classify_health(0) == "Red"


class TestSpilloverRisk:
    """Test spillover risk calculation."""

    def test_spillover_risk_low(self):
        """Test low spillover risk."""
        calc = HealthCalculator()
        risk = calc._calculate_spillover_risk(
            completion_pct=85,
            velocity_trend=10,
            days_remaining=5,
        )
        assert risk == "Low"

    def test_spillover_risk_high(self):
        """Test high spillover risk."""
        calc = HealthCalculator()
        risk = calc._calculate_spillover_risk(
            completion_pct=30,
            velocity_trend=-30,
            days_remaining=1,
        )
        assert risk == "High"

    def test_spillover_risk_medium(self):
        """Test medium spillover risk."""
        calc = HealthCalculator()
        risk = calc._calculate_spillover_risk(
            completion_pct=60,
            velocity_trend=-10,
            days_remaining=5,
        )
        assert risk == "Medium"


class TestCompletionProbability:
    """Test completion probability calculation."""

    def test_completion_probability_high(self):
        """Test high completion probability."""
        calc = HealthCalculator()
        prob = calc._calculate_completion_probability(
            completion_pct=90,
            velocity_trend=10,
            days_remaining=5,
        )
        assert prob > 80

    def test_completion_probability_low(self):
        """Test low completion probability."""
        calc = HealthCalculator()
        prob = calc._calculate_completion_probability(
            completion_pct=20,
            velocity_trend=-30,
            days_remaining=1,
        )
        assert prob < 50


class TestHealthCalculation:
    """Test complete health calculation."""

    def test_calculate_health_healthy_sprint(self):
        """Test health calculation for healthy sprint."""
        calc = HealthCalculator(historical_velocity=20.0)

        issue1 = Issue(
            key="TEST-1",
            summary="Done",
            status=IssueStatus.DONE,
            assignee="john",
            story_points=10,
            issue_type="Story",
            created_date=datetime.utcnow(),
            updated_date=datetime.utcnow(),
            status_changed_date=datetime.utcnow(),
        )

        issue2 = Issue(
            key="TEST-2",
            summary="In Progress",
            status=IssueStatus.IN_PROGRESS,
            assignee="jane",
            story_points=10,
            issue_type="Story",
            created_date=datetime.utcnow(),
            updated_date=datetime.utcnow(),
            status_changed_date=datetime.utcnow(),
        )

        sprint = Sprint(
            id="1",
            name="Sprint 1",
            board_id="TEST",
            start_date=datetime.utcnow() - timedelta(days=7),
            end_date=datetime.utcnow() + timedelta(days=7),
            state=SprintState.ACTIVE,
            issues=[issue1, issue2],
        )

        health = calc.calculate_health(sprint)

        assert health.sprint_id == "1"
        assert health.health_score >= 0
        assert health.health_score <= 100
        assert health.classification in ["Green", "Yellow", "Red"]
        assert health.completion_percentage == 50.0

    def test_calculate_health_at_risk_sprint(self):
        """Test health calculation for at-risk sprint."""
        calc = HealthCalculator(historical_velocity=30.0)

        issue1 = Issue(
            key="TEST-1",
            summary="Blocked",
            status=IssueStatus.BLOCKED,
            assignee="john",
            story_points=15,
            issue_type="Story",
            created_date=datetime.utcnow(),
            updated_date=datetime.utcnow() - timedelta(hours=30),
            status_changed_date=datetime.utcnow() - timedelta(hours=30),
        )

        issue2 = Issue(
            key="TEST-2",
            summary="In Progress",
            status=IssueStatus.IN_PROGRESS,
            assignee="jane",
            story_points=15,
            issue_type="Story",
            created_date=datetime.utcnow(),
            updated_date=datetime.utcnow(),
            status_changed_date=datetime.utcnow(),
        )

        sprint = Sprint(
            id="1",
            name="Sprint 1",
            board_id="TEST",
            start_date=datetime.utcnow() - timedelta(days=10),
            end_date=datetime.utcnow() + timedelta(days=4),
            state=SprintState.ACTIVE,
            issues=[issue1, issue2],
        )

        health = calc.calculate_health(sprint)

        assert health.health_score < 75
        assert health.blocked_issues_count >= 1

class TestSprintModelIntegration:
    """Test health calculator integration with Sprint and Issue models."""

    def test_blocked_issue_detected_from_blocked_reason(self):
        calc = HealthCalculator()

        issue = Issue(
            key="TEST-10",
            summary="API authentication failure",
            status=IssueStatus.IN_PROGRESS,
            blocked_reason="Waiting for external API access",
            story_points=5,
        )

        sprint = Sprint(
            id="10",
            name="Sprint 10",
            board_id="TEST",
            start_date=datetime.utcnow(),
            end_date=datetime.utcnow() + timedelta(days=7),
            state=SprintState.ACTIVE,
            issues=[issue],
        )

        health = calc.calculate_health(sprint)

        assert health.blocked_issues_count == 1
        assert health.health_score == 0

    def test_blocked_issue_detected_from_label(self):
        calc = HealthCalculator()

        issue = Issue(
            key="TEST-11",
            summary="Database issue",
            status=IssueStatus.IN_PROGRESS,
            labels=["blocked"],
            story_points=5,
        )

        sprint = Sprint(
            id="11",
            name="Sprint 11",
            board_id="TEST",
            start_date=datetime.utcnow(),
            end_date=datetime.utcnow() + timedelta(days=7),
            state=SprintState.ACTIVE,
            issues=[issue],
        )

        health = calc.calculate_health(sprint)

        assert health.blocked_issues_count == 1

    def test_stagnant_issue_count_is_calculated(self):
        calc = HealthCalculator()

        issue = Issue(
            key="TEST-12",
            summary="Stagnant issue",
            status=IssueStatus.IN_PROGRESS,
            story_points=5,
            status_changed_date=datetime.utcnow() - timedelta(hours=48),
        )

        sprint = Sprint(
            id="12",
            name="Sprint 12",
            board_id="TEST",
            start_date=datetime.utcnow() - timedelta(days=5),
            end_date=datetime.utcnow() + timedelta(days=5),
            state=SprintState.ACTIVE,
            issues=[issue],
        )

        health = calc.calculate_health(sprint)

        assert health.stagnant_issues_count == 1

    def test_overdue_issue_count_is_calculated(self):
        calc = HealthCalculator()

        issue = Issue(
            key="TEST-13",
            summary="Old unresolved issue",
            status=IssueStatus.IN_PROGRESS,
            story_points=5,
            created_date=datetime.utcnow() - timedelta(days=5),
        )

        sprint = Sprint(
            id="13",
            name="Sprint 13",
            board_id="TEST",
            start_date=datetime.utcnow() - timedelta(days=5),
            end_date=datetime.utcnow() + timedelta(days=5),
            state=SprintState.ACTIVE,
            issues=[issue],
        )

        health = calc.calculate_health(sprint)

        assert health.overdue_issues_count == 1
