"""Tests for retrospective analyzer."""

from datetime import datetime, timedelta

import pytest

from src.analysis.retrospective_analyzer import RetrospectiveAnalyzer
from src.models import Issue, IssueStatus, Sprint, SprintState


class TestRetrospectiveAnalyzerInitialization:
    """Test retrospective analyzer initialization."""

    def test_retrospective_analyzer_creation(self):
        """Test creating a retrospective analyzer."""
        analyzer = RetrospectiveAnalyzer()
        assert analyzer is not None


class TestSprintOutcomeAnalysis:
    """Test sprint outcome analysis."""

    def test_analyze_sprint_outcome_all_delivered(self):
        """Test analyzing sprint where all work was delivered."""
        analyzer = RetrospectiveAnalyzer()

        issue1 = Issue(
            key="TEST-1",
            summary="Done 1",
            status=IssueStatus.DONE,
            story_points=5,
            issue_type="Story",
            created_date=datetime.utcnow() - timedelta(days=14),
            updated_date=datetime.utcnow(),
            status_changed_date=datetime.utcnow(),
        )

        issue2 = Issue(
            key="TEST-2",
            summary="Done 2",
            status=IssueStatus.DONE,
            story_points=5,
            issue_type="Story",
            created_date=datetime.utcnow() - timedelta(days=14),
            updated_date=datetime.utcnow(),
            status_changed_date=datetime.utcnow(),
        )

        sprint = Sprint(
            id="1",
            name="Sprint 1",
            board_id="TEST",
            start_date=datetime.utcnow() - timedelta(days=14),
            end_date=datetime.utcnow(),
            state=SprintState.CLOSED,
            issues=[issue1, issue2],
        )

        analysis = analyzer.analyze_sprint_outcome(sprint)
        assert analysis["planned_story_points"] == 10
        assert analysis["delivered_story_points"] == 10
        assert analysis["spillover_story_points"] == 0
        assert analysis["delivery_rate"] == 100.0

    def test_analyze_sprint_outcome_partial_delivery(self):
        """Test analyzing sprint with partial delivery."""
        analyzer = RetrospectiveAnalyzer()

        issue1 = Issue(
            key="TEST-1",
            summary="Done",
            status=IssueStatus.DONE,
            story_points=5,
            issue_type="Story",
            created_date=datetime.utcnow() - timedelta(days=14),
            updated_date=datetime.utcnow(),
            status_changed_date=datetime.utcnow(),
        )

        issue2 = Issue(
            key="TEST-2",
            summary="Not done",
            status=IssueStatus.IN_PROGRESS,
            story_points=5,
            issue_type="Story",
            created_date=datetime.utcnow() - timedelta(days=14),
            updated_date=datetime.utcnow(),
            status_changed_date=datetime.utcnow(),
        )

        sprint = Sprint(
            id="1",
            name="Sprint 1",
            board_id="TEST",
            start_date=datetime.utcnow() - timedelta(days=14),
            end_date=datetime.utcnow(),
            state=SprintState.CLOSED,
            issues=[issue1, issue2],
        )

        analysis = analyzer.analyze_sprint_outcome(sprint)
        assert analysis["planned_story_points"] == 10
        assert analysis["delivered_story_points"] == 5
        assert analysis["spillover_story_points"] == 5
        assert analysis["delivery_rate"] == 50.0


class TestBottleneckAnalysis:
    """Test bottleneck analysis."""

    def test_analyze_bottlenecks(self):
        """Test identifying bottlenecks."""
        analyzer = RetrospectiveAnalyzer()

        issue = Issue(
            key="TEST-1",
            summary="Bottleneck issue",
            status=IssueStatus.IN_PROGRESS,
            story_points=5,
            issue_type="Story",
            created_date=datetime.utcnow() - timedelta(days=5),
            updated_date=datetime.utcnow(),
            status_changed_date=datetime.utcnow() - timedelta(days=4),
        )

        sprint = Sprint(
            id="1",
            name="Sprint 1",
            board_id="TEST",
            start_date=datetime.utcnow() - timedelta(days=14),
            end_date=datetime.utcnow(),
            state=SprintState.CLOSED,
            issues=[issue],
        )

        bottlenecks = analyzer._analyze_bottlenecks(sprint)
        assert len(bottlenecks) > 0
        assert bottlenecks[0]["issue_key"] == "TEST-1"


class TestHistoricalComparison:
    """Test historical comparison."""

    def test_compare_to_historical_no_history(self):
        """Test comparison with no historical data."""
        analyzer = RetrospectiveAnalyzer()

        issue = Issue(
            key="TEST-1",
            summary="Done",
            status=IssueStatus.DONE,
            story_points=5,
            issue_type="Story",
            created_date=datetime.utcnow() - timedelta(days=14),
            updated_date=datetime.utcnow(),
            status_changed_date=datetime.utcnow(),
        )

        sprint = Sprint(
            id="1",
            name="Sprint 1",
            board_id="TEST",
            start_date=datetime.utcnow() - timedelta(days=14),
            end_date=datetime.utcnow(),
            state=SprintState.CLOSED,
            issues=[issue],
        )

        comparison = analyzer._compare_to_historical(sprint, [])
        assert comparison["comparison_available"] is False

    def test_compare_to_historical_with_history(self):
        """Test comparison with historical data."""
        analyzer = RetrospectiveAnalyzer()

        # Create historical sprint
        hist_issue = Issue(
            key="HIST-1",
            summary="Done",
            status=IssueStatus.DONE,
            story_points=10,
            issue_type="Story",
            created_date=datetime.utcnow() - timedelta(days=28),
            updated_date=datetime.utcnow() - timedelta(days=14),
            status_changed_date=datetime.utcnow() - timedelta(days=14),
        )

        historical_sprint = Sprint(
            id="0",
            name="Sprint 0",
            board_id="TEST",
            start_date=datetime.utcnow() - timedelta(days=28),
            end_date=datetime.utcnow() - timedelta(days=14),
            state=SprintState.CLOSED,
            issues=[hist_issue],
        )

        # Create current sprint
        issue = Issue(
            key="TEST-1",
            summary="Done",
            status=IssueStatus.DONE,
            story_points=5,
            issue_type="Story",
            created_date=datetime.utcnow() - timedelta(days=14),
            updated_date=datetime.utcnow(),
            status_changed_date=datetime.utcnow(),
        )

        sprint = Sprint(
            id="1",
            name="Sprint 1",
            board_id="TEST",
            start_date=datetime.utcnow() - timedelta(days=14),
            end_date=datetime.utcnow(),
            state=SprintState.CLOSED,
            issues=[issue],
        )

        comparison = analyzer._compare_to_historical(sprint, [historical_sprint])
        assert comparison["comparison_available"] is True
        assert comparison["historical_sprint_count"] == 1


class TestActionItems:
    """Test action item generation."""

    def test_generate_action_items(self):
        """Test generating action items."""
        analyzer = RetrospectiveAnalyzer()

        issue = Issue(
            key="TEST-1",
            summary="Not done",
            status=IssueStatus.IN_PROGRESS,
            story_points=5,
            issue_type="Story",
            created_date=datetime.utcnow() - timedelta(days=14),
            updated_date=datetime.utcnow(),
            status_changed_date=datetime.utcnow(),
        )

        sprint = Sprint(
            id="1",
            name="Sprint 1",
            board_id="TEST",
            start_date=datetime.utcnow() - timedelta(days=14),
            end_date=datetime.utcnow(),
            state=SprintState.CLOSED,
            issues=[issue],
        )

        bottlenecks = []
        action_items = analyzer._generate_action_items(sprint, bottlenecks)
        assert len(action_items) > 0


class TestTeamVelocity:
    """Test team velocity calculation."""

    def test_get_team_velocity(self):
        """Test getting team velocity."""
        analyzer = RetrospectiveAnalyzer()

        issue1 = Issue(
            key="TEST-1",
            summary="Done 1",
            status=IssueStatus.DONE,
            story_points=5,
            issue_type="Story",
            created_date=datetime.utcnow() - timedelta(days=14),
            updated_date=datetime.utcnow(),
            status_changed_date=datetime.utcnow(),
        )

        issue2 = Issue(
            key="TEST-2",
            summary="Done 2",
            status=IssueStatus.DONE,
            story_points=8,
            issue_type="Story",
            created_date=datetime.utcnow() - timedelta(days=14),
            updated_date=datetime.utcnow(),
            status_changed_date=datetime.utcnow(),
        )

        sprint = Sprint(
            id="1",
            name="Sprint 1",
            board_id="TEST",
            start_date=datetime.utcnow() - timedelta(days=14),
            end_date=datetime.utcnow(),
            state=SprintState.CLOSED,
            issues=[issue1, issue2],
        )

        velocity = analyzer.get_team_velocity(sprint)
        assert velocity == 13


class TestCompletionRate:
    """Test completion rate calculation."""

    def test_get_completion_rate(self):
        """Test getting completion rate."""
        analyzer = RetrospectiveAnalyzer()

        issue1 = Issue(
            key="TEST-1",
            summary="Done",
            status=IssueStatus.DONE,
            story_points=5,
            issue_type="Story",
            created_date=datetime.utcnow() - timedelta(days=14),
            updated_date=datetime.utcnow(),
            status_changed_date=datetime.utcnow(),
        )

        issue2 = Issue(
            key="TEST-2",
            summary="Not done",
            status=IssueStatus.IN_PROGRESS,
            story_points=5,
            issue_type="Story",
            created_date=datetime.utcnow() - timedelta(days=14),
            updated_date=datetime.utcnow(),
            status_changed_date=datetime.utcnow(),
        )

        sprint = Sprint(
            id="1",
            name="Sprint 1",
            board_id="TEST",
            start_date=datetime.utcnow() - timedelta(days=14),
            end_date=datetime.utcnow(),
            state=SprintState.CLOSED,
            issues=[issue1, issue2],
        )

        rate = analyzer.get_completion_rate(sprint)
        assert rate == 50.0


class TestSpilloverIssues:
    """Test spillover issue identification."""

    def test_get_spillover_issues(self):
        """Test getting spillover issues."""
        analyzer = RetrospectiveAnalyzer()

        issue1 = Issue(
            key="TEST-1",
            summary="Done",
            status=IssueStatus.DONE,
            story_points=5,
            issue_type="Story",
            created_date=datetime.utcnow() - timedelta(days=14),
            updated_date=datetime.utcnow(),
            status_changed_date=datetime.utcnow(),
        )

        issue2 = Issue(
            key="TEST-2",
            summary="Not done",
            status=IssueStatus.IN_PROGRESS,
            story_points=5,
            issue_type="Story",
            created_date=datetime.utcnow() - timedelta(days=14),
            updated_date=datetime.utcnow(),
            status_changed_date=datetime.utcnow(),
        )

        sprint = Sprint(
            id="1",
            name="Sprint 1",
            board_id="TEST",
            start_date=datetime.utcnow() - timedelta(days=14),
            end_date=datetime.utcnow(),
            state=SprintState.CLOSED,
            issues=[issue1, issue2],
        )

        spillover = analyzer.get_spillover_issues(sprint)
        assert len(spillover) == 1
        assert spillover[0].key == "TEST-2"


class TestRetrospectiveSummary:
    """Test retrospective summary."""

    def test_get_retrospective_summary(self):
        """Test getting retrospective summary."""
        analyzer = RetrospectiveAnalyzer()

        issue1 = Issue(
            key="TEST-1",
            summary="Done",
            status=IssueStatus.DONE,
            story_points=5,
            issue_type="Story",
            created_date=datetime.utcnow() - timedelta(days=14),
            updated_date=datetime.utcnow(),
            status_changed_date=datetime.utcnow(),
        )

        issue2 = Issue(
            key="TEST-2",
            summary="Not done",
            status=IssueStatus.IN_PROGRESS,
            story_points=5,
            issue_type="Story",
            created_date=datetime.utcnow() - timedelta(days=14),
            updated_date=datetime.utcnow(),
            status_changed_date=datetime.utcnow(),
        )

        sprint = Sprint(
            id="1",
            name="Sprint 1",
            board_id="TEST",
            start_date=datetime.utcnow() - timedelta(days=14),
            end_date=datetime.utcnow(),
            state=SprintState.CLOSED,
            issues=[issue1, issue2],
        )

        summary = analyzer.get_retrospective_summary(sprint)
        assert summary["sprint_name"] == "Sprint 1"
        assert summary["planned_points"] == 10
        assert summary["delivered_points"] == 5
        assert summary["delivery_rate"] == "50.0%"
        assert summary["spillover_count"] == 1
