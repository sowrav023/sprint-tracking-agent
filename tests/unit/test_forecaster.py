"""Tests for forecaster."""

from datetime import datetime, timedelta

import pytest

from src.analysis.forecaster import Forecaster
from src.models import Issue, IssueStatus, Sprint, SprintState


class TestForecasterInitialization:
    """Test forecaster initialization."""

    def test_forecaster_creation(self):
        """Test creating a forecaster."""
        forecaster = Forecaster()
        assert forecaster.historical_velocity == 0.0

    def test_forecaster_with_velocity(self):
        """Test creating forecaster with historical velocity."""
        forecaster = Forecaster(historical_velocity=20.0)
        assert forecaster.historical_velocity == 20.0


class TestCompletionProbability:
    """Test completion probability prediction."""

    def test_completion_probability_all_done(self):
        """Test completion probability when all issues are done."""
        forecaster = Forecaster()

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
            start_date=datetime.utcnow() - timedelta(days=7),
            end_date=datetime.utcnow() + timedelta(days=7),
            state=SprintState.ACTIVE,
            issues=[issue1, issue2],
        )

        prob = forecaster.predict_completion_probability(sprint)
        assert prob == 100.0

    def test_completion_probability_half_done(self):
        """Test completion probability when half are done."""
        forecaster = Forecaster()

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
            start_date=datetime.utcnow() - timedelta(days=7),
            end_date=datetime.utcnow() + timedelta(days=7),
            state=SprintState.ACTIVE,
            issues=[issue1, issue2],
        )

        prob = forecaster.predict_completion_probability(sprint)
        assert 40 < prob < 60  # Should be around 50

    def test_completion_probability_bounds(self):
        """Test that completion probability is always between 0 and 100."""
        forecaster = Forecaster()

        issue = Issue(
            key="TEST-1",
            summary="Not started",
            status=IssueStatus.TODO,
            story_points=20,
            issue_type="Story",
            created_date=datetime.utcnow(),
            updated_date=datetime.utcnow(),
            status_changed_date=datetime.utcnow(),
        )

        sprint = Sprint(
            id="1",
            name="Sprint 1",
            board_id="TEST",
            start_date=datetime.utcnow() - timedelta(days=13),
            end_date=datetime.utcnow() + timedelta(hours=1),
            state=SprintState.ACTIVE,
            issues=[issue],
        )

        prob = forecaster.predict_completion_probability(sprint)
        assert 0 <= prob <= 100


class TestSpilloverPrediction:
    """Test spillover prediction."""

    def test_predict_spillover_no_risk(self):
        """Test spillover prediction with no risk."""
        forecaster = Forecaster()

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
            start_date=datetime.utcnow() - timedelta(days=7),
            end_date=datetime.utcnow() + timedelta(days=7),
            state=SprintState.ACTIVE,
            issues=[issue1, issue2],
        )

        spillover = forecaster.predict_spillover(sprint)
        assert spillover["spillover_risk"] == "Low"
        assert spillover["total_at_risk_count"] == 0

    def test_predict_spillover_high_risk(self):
        """Test spillover prediction with high risk."""
        forecaster = Forecaster()

        # Create many high-point issues not started
        issues = []
        for i in range(6):
            issue = Issue(
                key=f"TEST-{i}",
                summary=f"Not started {i}",
                status=IssueStatus.TODO,
                story_points=8,
                issue_type="Story",
                created_date=datetime.utcnow(),
                updated_date=datetime.utcnow(),
                status_changed_date=datetime.utcnow(),
            )
            issues.append(issue)

        sprint = Sprint(
            id="1",
            name="Sprint 1",
            board_id="TEST",
            start_date=datetime.utcnow() - timedelta(days=13),
            end_date=datetime.utcnow() + timedelta(hours=1),
            state=SprintState.ACTIVE,
            issues=issues,
        )

        spillover = forecaster.predict_spillover(sprint)
        assert spillover["spillover_risk"] == "High"
        assert spillover["total_at_risk_count"] > 0

    def test_at_risk_issues_identified(self):
        """Test that at-risk issues are properly identified."""
        forecaster = Forecaster()

        issue = Issue(
            key="TEST-1",
            summary="High point not started",
            status=IssueStatus.TODO,
            story_points=13,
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
            issues=[issue],
        )

        spillover = forecaster.predict_spillover(sprint)
        assert len(spillover["at_risk_issues"]) > 0
        assert spillover["at_risk_issues"][0]["issue_key"] == "TEST-1"


class TestCompletionDateForecast:
    """Test completion date forecasting."""

    def test_forecast_completion_date_all_done(self):
        """Test forecasting completion date when all done."""
        forecaster = Forecaster()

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

        sprint = Sprint(
            id="1",
            name="Sprint 1",
            board_id="TEST",
            start_date=datetime.utcnow() - timedelta(days=7),
            end_date=datetime.utcnow() + timedelta(days=7),
            state=SprintState.ACTIVE,
            issues=[issue1],
        )

        forecast_date = forecaster.forecast_completion_date(sprint)
        assert forecast_date is not None
        assert forecast_date <= datetime.utcnow() + timedelta(hours=1)

    def test_forecast_completion_date_in_progress(self):
        """Test forecasting completion date with in-progress work."""
        forecaster = Forecaster()

        issue1 = Issue(
            key="TEST-1",
            summary="Done",
            status=IssueStatus.DONE,
            story_points=5,
            issue_type="Story",
            created_date=datetime.utcnow() - timedelta(days=7),
            updated_date=datetime.utcnow() - timedelta(days=7),
            status_changed_date=datetime.utcnow() - timedelta(days=7),
        )

        issue2 = Issue(
            key="TEST-2",
            summary="In Progress",
            status=IssueStatus.IN_PROGRESS,
            story_points=5,
            issue_type="Story",
            created_date=datetime.utcnow() - timedelta(days=7),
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

        forecast_date = forecaster.forecast_completion_date(sprint)
        assert forecast_date is not None


class TestForecastSummary:
    """Test forecast summary."""

    def test_get_forecast_summary(self):
        """Test getting forecast summary."""
        forecaster = Forecaster()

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
            start_date=datetime.utcnow() - timedelta(days=7),
            end_date=datetime.utcnow() + timedelta(days=7),
            state=SprintState.ACTIVE,
            issues=[issue1, issue2],
        )

        summary = forecaster.get_forecast_summary(sprint)
        assert "completion_probability" in summary
        assert "spillover" in summary
        assert "forecast_completion_date" in summary
        assert summary["total_points"] == 10
        assert summary["completed_points"] == 5
        assert summary["remaining_points"] == 5
