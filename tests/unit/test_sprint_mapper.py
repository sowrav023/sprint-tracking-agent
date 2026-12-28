
import pytest
from datetime import datetime, timezone

from src.data_collection.sprint_mapper import (
    map_jira_issue,
    map_jira_sprint,
)
from src.models import (
    IssuePriority,
    IssueStatus,
    IssueType,
    SprintState,
)


@pytest.fixture
def jira_sprint():
    return {
        "id": 101,
        "name": "Sprint 101",
        "state": "active",
        "startDate": "2026-12-20T09:00:00.000Z",
        "endDate": "2027-01-03T18:00:00.000Z",
        "goal": "Complete payment automation",
    }


@pytest.fixture
def jira_issue():
    return {
        "key": "PAY-101",
        "summary": "Automate payment validation",
        "status": "In Progress",
        "priority": "High",
        "issue_type": "Story",
        "assignee": "John Doe",
        "story_points": 5,
        "labels": ["automation", "payment"],
        "created": "2026-12-20T09:00:00.000Z",
        "updated": "2026-12-25T10:00:00.000Z",
    }


def test_map_jira_issue(jira_issue):
    issue = map_jira_issue(jira_issue, "101")

    assert issue.key == "PAY-101"
    assert issue.summary == "Automate payment validation"
    assert issue.status == IssueStatus.IN_PROGRESS
    assert issue.priority == IssuePriority.HIGH
    assert issue.issue_type == IssueType.STORY
    assert issue.assignee == "John Doe"
    assert issue.story_points == 5
    assert issue.sprint_id == "101"


def test_unassigned_issue_becomes_none(jira_issue):
    jira_issue["assignee"] = "Unassigned"

    issue = map_jira_issue(jira_issue, "101")

    assert issue.assignee is None


def test_missing_assignee_becomes_none(jira_issue):
    jira_issue["assignee"] = None

    issue = map_jira_issue(jira_issue, "101")

    assert issue.assignee is None


def test_unknown_priority_defaults_to_medium(jira_issue):
    jira_issue["priority"] = "Trivial"

    issue = map_jira_issue(jira_issue, "101")

    assert issue.priority == IssuePriority.MEDIUM


def test_unknown_issue_type_defaults_to_task(jira_issue):
    jira_issue["issue_type"] = "Epic"

    issue = map_jira_issue(jira_issue, "101")

    assert issue.issue_type == IssueType.TASK


def test_map_jira_sprint(jira_sprint, jira_issue):
    sprint = map_jira_sprint(
        jira_sprint,
        board_id="10",
        issue_data=[jira_issue],
    )

    assert sprint.id == "101"
    assert sprint.name == "Sprint 101"
    assert sprint.board_id == "10"
    assert sprint.state == SprintState.ACTIVE
    assert len(sprint.issues) == 1
    assert sprint.issues[0].key == "PAY-101"


def test_empty_sprint_data_raises_error():
    with pytest.raises(ValueError):
        map_jira_sprint({}, board_id="10")


def test_missing_sprint_id_raises_error():
    with pytest.raises(ValueError):
        map_jira_sprint(
            {
                "name": "Sprint without ID",
                "startDate": "2026-12-20T09:00:00Z",
                "endDate": "2027-01-03T18:00:00Z",
            },
            board_id="10",
        )


def test_invalid_required_date_raises_error(jira_sprint):
    jira_sprint["startDate"] = "invalid-date"

    with pytest.raises(ValueError):
        map_jira_sprint(jira_sprint, board_id="10")


def test_feature_issue_type_maps_to_story(jira_issue):
    jira_issue["issue_type"] = "Feature"

    issue = map_jira_issue(jira_issue, "101")

    assert issue.issue_type == IssueType.STORY


def test_idea_status_maps_to_todo(jira_issue):
    jira_issue["status"] = "Idea"

    issue = map_jira_issue(jira_issue, "101")

    assert issue.status == IssueStatus.TODO
