"""Pytest configuration and fixtures."""

import json
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List
from unittest.mock import MagicMock, patch

import pytest

from src.config import Settings
from src.models import Alert, AlertSeverity, AlertType, Issue, IssueStatus, Sprint, SprintState


@pytest.fixture
def config():
    """Provide test configuration."""
    return Settings(
        jira_url="https://test.atlassian.net",
        jira_email="test@example.com",
        jira_token="test-token",
        jira_board_ids="TEST,PROJ",
        slack_token="xoxb-test-token",
        slack_channel_standup="#test-standup",
        slack_channel_alerts="#test-alerts",
        state_storage_path="/tmp/test_state",
        history_storage_path="/tmp/test_history",
        audit_storage_path="/tmp/test_audit",
        log_path="/tmp/test_logs",
    )


@pytest.fixture
def sample_issue():
    """Provide sample issue."""
    return Issue(
        key="TEST-1",
        summary="Test issue",
        status=IssueStatus.IN_PROGRESS,
        assignee="john.doe",
        story_points=5,
        issue_type="Story",
        priority="High",
        labels=["backend", "urgent"],
        created_date=datetime.utcnow() - timedelta(days=5),
        updated_date=datetime.utcnow() - timedelta(hours=2),
        status_changed_date=datetime.utcnow() - timedelta(hours=2),
    )


@pytest.fixture
def sample_blocked_issue():
    """Provide sample blocked issue."""
    return Issue(
        key="TEST-2",
        summary="Blocked issue",
        status=IssueStatus.BLOCKED,
        assignee="jane.smith",
        story_points=8,
        issue_type="Story",
        priority="Highest",
        labels=["blocked", "critical"],
        created_date=datetime.utcnow() - timedelta(days=3),
        updated_date=datetime.utcnow() - timedelta(hours=25),
        status_changed_date=datetime.utcnow() - timedelta(hours=25),
        blocked_reason="Waiting for API response",
    )


@pytest.fixture
def sample_done_issue():
    """Provide sample completed issue."""
    return Issue(
        key="TEST-3",
        summary="Completed issue",
        status=IssueStatus.DONE,
        assignee="bob.wilson",
        story_points=3,
        issue_type="Task",
        priority="Medium",
        labels=["completed"],
        created_date=datetime.utcnow() - timedelta(days=7),
        updated_date=datetime.utcnow() - timedelta(hours=1),
        status_changed_date=datetime.utcnow() - timedelta(hours=1),
    )


@pytest.fixture
def sample_sprint(sample_issue, sample_blocked_issue, sample_done_issue):
    """Provide sample sprint."""
    return Sprint(
        id="1",
        name="Sprint 1",
        board_id="TEST",
        start_date=datetime.utcnow() - timedelta(days=7),
        end_date=datetime.utcnow() + timedelta(days=7),
        state=SprintState.ACTIVE,
        issues=[sample_issue, sample_blocked_issue, sample_done_issue],
        goal="Complete core features",
    )


@pytest.fixture
def sample_alert():
    """Provide sample alert."""
    return Alert(
        alert_id="alert-1",
        sprint_id="1",
        board_id="TEST",
        alert_type=AlertType.BLOCKED_ISSUE,
        severity=AlertSeverity.HIGH,
        issue_key="TEST-2",
        message="Issue TEST-2 has been blocked for more than 24 hours",
        recommended_action="Investigate blocker and resolve",
        owner="jane.smith",
        affected_issues=["TEST-2"],
    )


@pytest.fixture
def mock_jira_client():
    """Provide mock Jira client."""
    mock = MagicMock()
    mock.fetch_active_sprint.return_value = {
        "id": "1",
        "name": "Sprint 1",
        "startDate": "2024-01-01T00:00:00Z",
        "endDate": "2024-01-14T23:59:59Z",
        "state": "ACTIVE",
    }
    mock.fetch_sprint_issues.return_value = [
        {
            "key": "TEST-1",
            "summary": "Test issue",
            "status": {"name": "In Progress"},
            "assignee": {"displayName": "John Doe"},
            "customfield_10000": 5,
            "labels": ["backend"],
            "created": "2024-01-01T00:00:00Z",
            "updated": "2024-01-08T12:00:00Z",
        }
    ]
    return mock


@pytest.fixture
def mock_slack_client():
    """Provide mock Slack client."""
    mock = MagicMock()
    mock.post_message.return_value = {"ok": True, "ts": "1234567890.123456"}
    return mock


@pytest.fixture
def temp_state_dir(tmp_path):
    """Provide temporary state directory."""
    state_dir = tmp_path / "state"
    state_dir.mkdir()
    return state_dir


@pytest.fixture
def temp_audit_dir(tmp_path):
    """Provide temporary audit directory."""
    audit_dir = tmp_path / "audit"
    audit_dir.mkdir()
    return audit_dir


@pytest.fixture(autouse=True)
def reset_config():
    """Reset config before each test."""
    from src.config import reset_config

    reset_config()
    yield
    reset_config()
