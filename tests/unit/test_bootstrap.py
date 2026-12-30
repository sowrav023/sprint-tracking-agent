
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

import src.bootstrap as bootstrap


@pytest.fixture
def config(tmp_path):
    return SimpleNamespace(
        jira_url="https://example.atlassian.net",
        jira_token="test-token",
        jira_email="test@example.com",
        jira_board_ids=["BOARD-1", "BOARD-2"],
        teams_enabled=False,
        teams_webhook_url=None,
        gmail_enabled=False,
        gmail_address=None,
        gmail_app_password=None,
        email_recipients=[],
        smtp_host="smtp.gmail.com",
        smtp_port=587,
        request_timeout_seconds=30,
        max_retries=3,
        state_storage_path=str(tmp_path / "state"),
        history_storage_path=str(tmp_path / "history"),
        fetch_interval_hours=1,
        standup_time="09:00",
        standup_timezone="Asia/Kolkata",
        get_board_ids=lambda: ["BOARD-1", "BOARD-2"],
    )


def mock_bootstrap_dependencies(monkeypatch):
    names = [
        "JiraClient",
        "SprintStateManager",
        "HealthCalculator",
        "BlockerDetector",
        "AlertEngine",
        "CommentAnalyzer",
        "RetrospectiveAnalyzer",
        "ReportGenerator",
        "EmailNotificationService",
        "Scheduler",
    ]

    mocks = {}

    for name in names:
        constructor = Mock(name=name)
        mocks[name] = constructor
        monkeypatch.setattr(bootstrap, name, constructor)

    return mocks


def test_create_application_success_without_teams(config, monkeypatch):
    mocks = mock_bootstrap_dependencies(monkeypatch)

    application = bootstrap.create_application(config)

    assert application is not None
    mocks["JiraClient"].assert_called_once()
    mocks["SprintStateManager"].assert_called_once()
    mocks["CommentAnalyzer"].assert_called_once()
    mocks["RetrospectiveAnalyzer"].assert_called_once()
    mocks["ReportGenerator"].assert_called_once()
    mocks["EmailNotificationService"].assert_not_called()
    mocks["Scheduler"].assert_called_once()


def test_create_application_rejects_missing_board_ids(config):
    config.jira_board_ids = []

    with pytest.raises(ValueError, match="Jira board ID"):
        bootstrap.create_application(config)


def test_create_application_does_not_require_teams(config, monkeypatch):
    config.teams_enabled = False
    config.teams_webhook_url = None

    mock_bootstrap_dependencies(monkeypatch)

    application = bootstrap.create_application(config)

    assert application is not None


def test_create_application_enables_gmail(config, monkeypatch):
    config.gmail_enabled = True
    config.gmail_address = "sender@example.com"
    config.gmail_app_password = "test-app-password"
    config.email_recipients = ["recipient@example.com"]

    mocks = mock_bootstrap_dependencies(monkeypatch)

    application = bootstrap.create_application(config)

    assert application is not None
    mocks["EmailNotificationService"].assert_called_once_with(
        gmail_address="sender@example.com",
        app_password="test-app-password",
        recipients=["recipient@example.com"],
        smtp_host="smtp.gmail.com",
        smtp_port=587,
    )


def test_create_application_rejects_missing_gmail_credentials(
    config,
    monkeypatch,
):
    config.gmail_enabled = True
    config.gmail_address = None
    config.gmail_app_password = None
    config.email_recipients = ["recipient@example.com"]

    mock_bootstrap_dependencies(monkeypatch)

    with pytest.raises(ValueError, match="GMAIL_ADDRESS"):
        bootstrap.create_application(config)


def test_create_application_rejects_missing_email_recipients(
    config,
    monkeypatch,
):
    config.gmail_enabled = True
    config.gmail_address = "sender@example.com"
    config.gmail_app_password = "test-app-password"
    config.email_recipients = []

    mock_bootstrap_dependencies(monkeypatch)

    with pytest.raises(ValueError, match="EMAIL_RECIPIENTS"):
        bootstrap.create_application(config)


def test_start_application_uses_configured_interval(config, monkeypatch):
    application = Mock()

    monkeypatch.setattr(
        bootstrap,
        "create_application",
        Mock(return_value=application),
    )

    result = bootstrap.start_application(
        config=config,
        start_immediately=False,
    )

    assert result is application

    application.start_polling.assert_called_once_with(
        board_ids=["BOARD-1", "BOARD-2"],
        interval_minutes=60,
        start_immediately=False,
    )


def test_start_application_rejects_non_positive_interval(
    config,
    monkeypatch,
):
    config.fetch_interval_hours = 0

    monkeypatch.setattr(
        bootstrap,
        "create_application",
        Mock(return_value=Mock()),
    )

    with pytest.raises(ValueError, match="FETCH_INTERVAL_HOURS"):
        bootstrap.start_application(config)
