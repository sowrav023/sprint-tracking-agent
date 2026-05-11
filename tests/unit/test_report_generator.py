"""Unit tests for Report Generator."""

from datetime import datetime, timedelta
from unittest.mock import MagicMock

import pytest

from src.analysis import BlockerDetector, HealthCalculator, RetrospectiveAnalyzer
from src.models import (
    Alert,
    AlertSeverity,
    AlertType,
    DailySummary,
    Issue,
    IssueStatus,
    Retrospective,
    Sprint,
    SprintHealth,
    SprintState,
)
from src.reporting import ReportGenerator, SlackFormatter


@pytest.fixture
def health_calculator():
    """Create health calculator mock."""
    return MagicMock(spec=HealthCalculator)


@pytest.fixture
def blocker_detector():
    """Create blocker detector mock."""
    return MagicMock(spec=BlockerDetector)


@pytest.fixture
def retrospective_analyzer():
    """Create retrospective analyzer mock."""
    return MagicMock(spec=RetrospectiveAnalyzer)


@pytest.fixture
def report_generator(health_calculator, blocker_detector, retrospective_analyzer):
    """Create report generator instance."""
    return ReportGenerator(health_calculator, blocker_detector, retrospective_analyzer)


@pytest.fixture
def sample_sprint():
    """Create sample sprint for testing."""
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
            status=IssueStatus.DONE,
            assignee="alice",
            story_points=5,
            issue_type="Story",
            priority="High",
            labels=[],
            created_date=datetime.utcnow() - timedelta(days=10),
            updated_date=datetime.utcnow() - timedelta(hours=2),
            status_changed_date=datetime.utcnow() - timedelta(hours=2),
        ),
        Issue(
            key="PROJ-2",
            summary="Feature B",
            status=IssueStatus.IN_PROGRESS,
            assignee="bob",
            story_points=8,
            issue_type="Story",
            priority="High",
            labels=[],
            created_date=datetime.utcnow() - timedelta(days=10),
            updated_date=datetime.utcnow() - timedelta(hours=1),
            status_changed_date=datetime.utcnow() - timedelta(hours=1),
        ),
        Issue(
            key="PROJ-3",
            summary="Feature C",
            status=IssueStatus.TODO,
            assignee=None,
            story_points=3,
            issue_type="Story",
            priority="Medium",
            labels=["blocked"],
            created_date=datetime.utcnow() - timedelta(days=10),
            updated_date=datetime.utcnow() - timedelta(hours=50),
            status_changed_date=datetime.utcnow() - timedelta(hours=50),
        ),
    ]
    return issues


@pytest.fixture
def sample_health():
    """Create sample sprint health."""
    return SprintHealth(
        sprint_id="SPRINT-1",
        board_id="PROJ",
        health_score=75,
        classification="Green",
        completion_percentage=60.0,
        velocity_trend=5.0,
        blocked_issues_count=1,
        stagnant_issues_count=1,
        overdue_issues_count=0,
        unassigned_issues_count=1,
        team_workload_balance=0.8,
        scope_creep_percentage=15.0,
        spillover_risk="Low",
        completion_probability=70.0,
    )


class TestDailyStandupGeneration:
    """Test daily standup report generation."""

    def test_generate_daily_standup_basic(self, report_generator, sample_sprint, sample_issues, sample_health):
        """Test basic daily standup generation."""
        sample_sprint.issues = sample_issues

        blockers = [
            {
                "issue_key": "PROJ-3",
                "issue_summary": "Feature C",
                "reason": "Blocked label",
                "severity": "High",
                "age_hours": 50,
                "assignee": None,
                "story_points": 3,
                "affected_issues": [],
            }
        ]

        alerts = []

        summary = report_generator.generate_daily_standup(
            sample_sprint, sample_health, blockers, alerts, jira_board_url="https://jira.example.com/board/1"
        )

        assert summary.sprint_id == "SPRINT-1"
        assert summary.sprint_name == "Sprint 1"
        assert summary.health_score == 75
        assert summary.health_classification == "Green"
        assert summary.completion_percentage == 60.0
        assert summary.completion_probability == 70.0
        assert len(summary.blockers) == 1
        assert summary.jira_board_url == "https://jira.example.com/board/1"

    def test_generate_daily_standup_completed_today(self, report_generator, sample_sprint, sample_issues, sample_health):
        """Test completed today tracking."""
        sample_sprint.issues = sample_issues

        # Create previous summary with PROJ-2 as completed
        previous_summary = DailySummary(
            sprint_id="SPRINT-1",
            board_id="PROJ",
            sprint_name="Sprint 1",
            health_score=70,
            health_classification="Green",
            completion_percentage=50.0,
            completed_today=["PROJ-2"],
        )

        summary = report_generator.generate_daily_standup(
            sample_sprint, sample_health, [], [], previous_summary=previous_summary
        )

        # PROJ-1 should be in completed_today (not PROJ-2 since it was already completed)
        assert "PROJ-1" in summary.completed_today

    def test_generate_daily_standup_in_progress(self, report_generator, sample_sprint, sample_issues, sample_health):
        """Test in-progress issues tracking."""
        sample_sprint.issues = sample_issues

        summary = report_generator.generate_daily_standup(sample_sprint, sample_health, [], [])

        assert "PROJ-2" in summary.in_progress

    def test_generate_daily_standup_stale_issues(self, report_generator, sample_sprint, sample_issues, sample_health):
        """Test stale issues detection."""
        sample_sprint.issues = sample_issues

        summary = report_generator.generate_daily_standup(sample_sprint, sample_health, [], [])

        assert "PROJ-3" in summary.stale_issues

    def test_generate_daily_standup_at_risk_issues(self, report_generator, sample_sprint, sample_issues, sample_health):
        """Test at-risk issues identification."""
        sample_sprint.issues = sample_issues

        summary = report_generator.generate_daily_standup(sample_sprint, sample_health, [], [])

        # PROJ-3 is blocked and stale, so it should be at-risk
        assert "PROJ-3" in summary.at_risk_issues

    def test_generate_daily_standup_recommended_focus(self, report_generator, sample_sprint, sample_issues, sample_health):
        """Test recommended focus generation."""
        sample_sprint.issues = sample_issues

        summary = report_generator.generate_daily_standup(sample_sprint, sample_health, [], [])

        assert len(summary.recommended_focus) > 0

    def test_generate_daily_standup_metrics(self, report_generator, sample_sprint, sample_issues, sample_health):
        """Test metrics calculation."""
        sample_sprint.issues = sample_issues

        summary = report_generator.generate_daily_standup(sample_sprint, sample_health, [], [])

        assert summary.metrics["total_story_points"] == 16
        assert summary.metrics["completed_story_points"] == 5
        assert summary.metrics["in_progress_story_points"] == 8
        assert summary.metrics["blocked_issues_count"] == 1


class TestRetrospectiveGeneration:
    """Test retrospective report generation."""

    def test_generate_retrospective_basic(self, report_generator, sample_sprint, sample_issues, sample_health):
        """Test basic retrospective generation."""
        sample_sprint.issues = sample_issues
        report_generator.retrospective_analyzer.analyze_sprint_outcome.return_value = {
            "bottlenecks": [{"issue_key": "PROJ-3"}]
        }

        blockers = [
            {
                "issue_key": "PROJ-3",
                "reason": "Blocked label",
                "severity": "High",
            }
        ]

        retrospective = report_generator.generate_retrospective(sample_sprint, sample_health, blockers)

        assert retrospective.sprint_id == "SPRINT-1"
        assert retrospective.sprint_name == "Sprint 1"
        assert retrospective.planned_story_points == 16
        assert retrospective.delivered_story_points == 5
        assert retrospective.completion_rate == 31.25

    def test_generate_retrospective_spillover(self, report_generator, sample_sprint, sample_issues, sample_health):
        """Test spillover calculation."""
        sample_sprint.issues = sample_issues
        report_generator.retrospective_analyzer.analyze_sprint_outcome.return_value = {
            "bottlenecks": []
        }

        retrospective = report_generator.generate_retrospective(sample_sprint, sample_health, [])

        # PROJ-2 and PROJ-3 are not done, so they spill over
        assert len(retrospective.spillover_issues) == 2
        assert retrospective.spillover_story_points == 11

    def test_generate_retrospective_velocity(self, report_generator, sample_sprint, sample_issues, sample_health):
        """Test velocity calculation."""
        sample_sprint.issues = sample_issues
        report_generator.retrospective_analyzer.analyze_sprint_outcome.return_value = {
            "bottlenecks": []
        }

        retrospective = report_generator.generate_retrospective(sample_sprint, sample_health, [])

        assert retrospective.velocity == 5  # Only PROJ-1 is done

    def test_generate_retrospective_action_items(self, report_generator, sample_sprint, sample_issues, sample_health):
        """Test action items generation."""
        sample_sprint.issues = sample_issues
        report_generator.retrospective_analyzer.analyze_sprint_outcome.return_value = {
            "bottlenecks": [{"issue_key": "PROJ-3"}]
        }

        retrospective = report_generator.generate_retrospective(sample_sprint, sample_health, [])

        assert len(retrospective.action_items) > 0

    def test_generate_retrospective_comparison(self, report_generator, sample_sprint, sample_issues, sample_health):
        """Test comparison to previous sprints."""
        sample_sprint.issues = sample_issues
        report_generator.retrospective_analyzer.analyze_sprint_outcome.return_value = {
            "bottlenecks": []
        }

        # Create previous sprints
        previous_sprint1 = Sprint(
            id="SPRINT-0",
            name="Sprint 0",
            board_id="PROJ",
            state=SprintState.CLOSED,
            start_date=datetime.utcnow() - timedelta(days=19),
            end_date=datetime.utcnow() - timedelta(days=12),
            issues=[
                Issue(
                    key="PROJ-10",
                    summary="Old Feature",
                    status=IssueStatus.DONE,
                    assignee="alice",
                    story_points=8,
                    issue_type="Story",
                    priority="High",
                    labels=[],
                    created_date=datetime.utcnow() - timedelta(days=20),
                    updated_date=datetime.utcnow() - timedelta(days=12),
                    status_changed_date=datetime.utcnow() - timedelta(days=12),
                )
            ],
        )

        retrospective = report_generator.generate_retrospective(
            sample_sprint, sample_health, [], previous_sprints=[previous_sprint1]
        )

        assert "current_velocity" in retrospective.comparison_to_previous
        assert "average_previous_velocity" in retrospective.comparison_to_previous


class TestReportSummaries:
    """Test report summary generation."""

    def test_get_report_summary(self, report_generator, sample_health):
        """Test daily report summary."""
        summary = DailySummary(
            sprint_id="SPRINT-1",
            board_id="PROJ",
            sprint_name="Sprint 1",
            health_score=75,
            health_classification="Green",
            completion_percentage=60.0,
            completed_today=["PROJ-1"],
            in_progress=["PROJ-2"],
            blockers=["PROJ-3"],
            stale_issues=["PROJ-4"],
            at_risk_issues=["PROJ-3"],
            overloaded_engineers=["alice"],
            completion_probability=70.0,
            spillover_risk="Low",
        )

        report_summary = report_generator.get_report_summary(summary)

        assert report_summary["sprint_id"] == "SPRINT-1"
        assert report_summary["health_score"] == 75
        assert report_summary["completion_percentage"] == 60.0
        assert report_summary["completed_today"] == 1
        assert report_summary["blockers"] == 1

    def test_get_retrospective_summary(self, report_generator):
        """Test retrospective summary."""
        retrospective = Retrospective(
            sprint_id="SPRINT-1",
            board_id="PROJ",
            sprint_name="Sprint 1",
            planned_story_points=16,
            delivered_story_points=5,
            completion_rate=31.25,
            velocity=5,
            spillover_issues=["PROJ-2", "PROJ-3"],
            spillover_story_points=11,
            bottleneck_issues=["PROJ-3"],
            action_items=["Improve estimation"],
        )

        retro_summary = report_generator.get_retrospective_summary(retrospective)

        assert retro_summary["sprint_id"] == "SPRINT-1"
        assert retro_summary["planned_story_points"] == 16
        assert retro_summary["delivered_story_points"] == 5
        assert retro_summary["completion_rate"] == 31.25
        assert retro_summary["spillover_issues_count"] == 2


class TestSlackFormatting:
    """Test Slack message formatting."""

    def test_format_daily_standup(self):
        """Test daily standup Slack formatting."""
        summary = DailySummary(
            sprint_id="SPRINT-1",
            board_id="PROJ",
            sprint_name="Sprint 1",
            health_score=75,
            health_classification="Green",
            completion_percentage=60.0,
            completed_today=["PROJ-1"],
            in_progress=["PROJ-2"],
            blockers=["PROJ-3"],
            at_risk_issues=["PROJ-3"],
            completion_probability=70.0,
            spillover_risk="Low",
            jira_board_url="https://jira.example.com/board/1",
        )

        message = SlackFormatter.format_daily_standup(summary)

        assert "blocks" in message
        assert "text" in message
        assert len(message["blocks"]) > 0
        assert "Sprint 1" in message["text"]

    def test_format_retrospective(self):
        """Test retrospective Slack formatting."""
        retrospective = Retrospective(
            sprint_id="SPRINT-1",
            board_id="PROJ",
            sprint_name="Sprint 1",
            planned_story_points=16,
            delivered_story_points=5,
            completion_rate=31.25,
            velocity=5,
            spillover_issues=["PROJ-2"],
            spillover_story_points=8,
            bottleneck_issues=["PROJ-3"],
            action_items=["Improve estimation"],
        )

        message = SlackFormatter.format_retrospective(retrospective)

        assert "blocks" in message
        assert "text" in message
        assert len(message["blocks"]) > 0
        assert "Sprint 1" in message["text"]

    def test_format_alert(self):
        """Test alert Slack formatting."""
        alert = Alert(
            alert_id="1",
            sprint_id="SPRINT-1",
            board_id="PROJ",
            alert_type=AlertType.BLOCKED_ISSUE,
            severity=AlertSeverity.HIGH,
            timestamp=datetime.utcnow(),
            issue_key="PROJ-1",
            message="Issue PROJ-1 is blocked",
            recommended_action="Resolve blocker",
            affected_issues=["PROJ-2"],
        )

        message = SlackFormatter.format_alert(alert)

        assert "blocks" in message
        assert "text" in message
        assert "color" in message
        assert "PROJ-1" in message["text"]

    def test_format_alert_batch(self):
        """Test alert batch Slack formatting."""
        alerts = [
            Alert(
                alert_id="1",
                sprint_id="SPRINT-1",
                board_id="PROJ",
                alert_type=AlertType.BLOCKED_ISSUE,
                severity=AlertSeverity.CRITICAL,
                timestamp=datetime.utcnow(),
                issue_key="PROJ-1",
                message="Issue PROJ-1 is blocked",
                recommended_action="Resolve blocker",
            ),
            Alert(
                alert_id="2",
                sprint_id="SPRINT-1",
                board_id="PROJ",
                alert_type=AlertType.HEALTH_DEGRADATION,
                severity=AlertSeverity.HIGH,
                timestamp=datetime.utcnow(),
                message="Sprint health is critical",
                recommended_action="Review scope",
            ),
        ]

        message = SlackFormatter.format_alert_batch(alerts)

        assert "blocks" in message
        assert "text" in message
        assert "2 Alert(s)" in message["text"]

    def test_health_emoji_mapping(self):
        """Test health emoji mapping."""
        assert SlackFormatter._get_health_emoji("Green") == "🟢"
        assert SlackFormatter._get_health_emoji("Yellow") == "🟡"
        assert SlackFormatter._get_health_emoji("Red") == "🔴"

    def test_severity_emoji_mapping(self):
        """Test severity emoji mapping."""
        assert SlackFormatter._get_severity_emoji(AlertSeverity.CRITICAL) == "🚨"
        assert SlackFormatter._get_severity_emoji(AlertSeverity.HIGH) == "⚠️"
        assert SlackFormatter._get_severity_emoji(AlertSeverity.MEDIUM) == "🔔"

    def test_severity_color_mapping(self):
        """Test severity color mapping."""
        assert SlackFormatter._get_severity_color(AlertSeverity.CRITICAL) == "#FF0000"
        assert SlackFormatter._get_severity_color(AlertSeverity.HIGH) == "#FF9900"
        assert SlackFormatter._get_severity_color(AlertSeverity.MEDIUM) == "#FFFF00"
