
from datetime import datetime, timedelta

import pytest

from src.models import (
    Alert,
    AlertSeverity,
    AlertType,
    DailySummary,
    Issue,
    IssueStatus,
    Sprint,
    SprintHealth,
    SprintState,
    Retrospective,
)
from src.teams_integration.teams_message_builder import (
    TeamsMessageBuilder,
)


@pytest.fixture
def sprint():
    return Sprint(
        id="101",
        name="Sprint 1",
        board_id="10",
        start_date=datetime.utcnow() - timedelta(days=7),
        end_date=datetime.utcnow() + timedelta(days=7),
        state=SprintState.ACTIVE,
        goal="Complete authentication module",
        issues=[
            Issue(
                key="QA-101",
                summary="Login testing",
                status=IssueStatus.DONE,
                story_points=5,
            ),
            Issue(
                key="QA-102",
                summary="API testing",
                status=IssueStatus.IN_PROGRESS,
                story_points=3,
            ),
        ],
    )


@pytest.fixture
def health():
    return SprintHealth(
        sprint_id="101",
        board_id="10",
        health_score=75,
        completion_percentage=62.5,
        classification="Green",
        completion_probability=80,
        blocked_issues_count=1,
        stagnant_issues_count=2,
        overdue_issues_count=0,
        unassigned_issues_count=1,
    )


@pytest.fixture
def alert():
    return Alert(
        alert_id="alert-001",
        sprint_id="101",
        board_id="10",
        alert_type=AlertType.BLOCKED_ISSUE,
        severity=AlertSeverity.HIGH,
        message="QA-102 is blocked",
        recommended_action="Investigate the blocker",
        issue_key="QA-102",
        owner="Tester",
        affected_issues=["QA-103"],
    )


@pytest.fixture
def daily_summary():
    return DailySummary(
        sprint_id="101",
        board_id="10",
        sprint_name="Sprint 1",
        health_score=75,
        health_classification="Green",
        completion_percentage=62.5,
        completed_today=["QA-101"],
        in_progress=["QA-102"],
        blockers=["QA-103"],
        top_risks=["API dependency"],
        recommended_focus=["Resolve API blocker"],
        jira_board_url="https://example.atlassian.net",
    )


@pytest.fixture
def retrospective():
    return Retrospective(
        sprint_id="101",
        board_id="10",
        sprint_name="Sprint 1",
        planned_story_points=40,
        delivered_story_points=35,
        completion_rate=87.5,
        velocity=35,
        spillover_issues=["QA-104"],
        spillover_story_points=5,
        bottleneck_issues=["QA-103"],
        common_blockers=["Environment availability"],
        action_items=["Improve test environment stability"],
    )


def test_build_sprint_health_card(sprint, health):
    card = TeamsMessageBuilder.build_sprint_health_card(
        sprint, health
    )

    assert card["type"] == "AdaptiveCard"
    assert card["version"] == "1.4"
    assert card["body"]
    assert any(
        "Sprint Health" in item.get("text", "")
        for item in card["body"]
    )


def test_build_alert_card(alert):
    card = TeamsMessageBuilder.build_alert_card(alert)

    assert card["type"] == "AdaptiveCard"
    assert any(
        "QA-102 is blocked" in item.get("text", "")
        for item in card["body"]
    )


def test_build_alert_batch_card(alert):
    card = TeamsMessageBuilder.build_alert_batch_card([alert])

    assert card["type"] == "AdaptiveCard"
    assert any(
        "1 alert(s) generated" in item.get("text", "")
        for item in card["body"]
    )


def test_build_empty_alert_batch():
    card = TeamsMessageBuilder.build_alert_batch_card([])

    assert card["type"] == "AdaptiveCard"
    assert any(
        "No alerts to report" in item.get("text", "")
        for item in card["body"]
    )


def test_build_daily_standup_card(daily_summary):
    card = TeamsMessageBuilder.build_daily_standup_card(
        daily_summary
    )

    assert card["type"] == "AdaptiveCard"
    assert card["actions"][0]["url"] == (
        "https://example.atlassian.net"
    )


def test_build_retrospective_card(retrospective):
    card = TeamsMessageBuilder.build_retrospective_card(
        retrospective
    )

    assert any(
    fact["value"] == "87.5%"
    for item in card["body"]
    if item.get("type") == "FactSet"
    for fact in item.get("facts", [])
)
