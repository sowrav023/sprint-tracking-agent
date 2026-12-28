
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
        teams_enabled=True,
        teams_webhook_url="https://example.com/webhook",
        request_timeout_seconds=30,
        max_retries=3,
        state_storage_path=str(tmp_path / "state"),
        history_storage_path=str(tmp_path / "history"),
        fetch_interval_hours=1,
        get_board_ids=lambda: ["BOARD-1", "BOARD-2"],
    )


def test_create_application_success(config, monkeypatch):
    constructors = [
        "JiraClient",
        "SprintStateManager",
        "HealthCalculator",
        "BlockerDetector",
        "AlertEngine",
        "TeamsMessageQueue",
        "TeamsClient",
        "TeamsNotificationService",
        "Scheduler",
    ]

    mocks = {}

    for name in constructors:
        constructor = Mock(name=name)
        mocks[name] = constructor
        monkeypatch.setattr(bootstrap, name, constructor)

    application = bootstrap.create_application(config)

    assert application is not None
    mocks["JiraClient"].assert_called_once()
    mocks["SprintStateManager"].assert_called_once()
    mocks["TeamsClient"].assert_called_once()
    mocks["TeamsNotificationService"].assert_called_once()
    mocks["Scheduler"].assert_called_once()


def test_create_application_rejects_missing_board_ids(config):
    config.jira_board_ids = []

    with pytest.raises(ValueError, match="Jira board ID"):
        bootstrap.create_application(config)


def test_create_application_rejects_disabled_teams(config):
    config.teams_enabled = False

    with pytest.raises(ValueError, match="TEAMS_ENABLED"):
        bootstrap.create_application(config)


def test_create_application_rejects_missing_webhook(config):
    config.teams_webhook_url = None

    with pytest.raises(ValueError, match="TEAMS_WEBHOOK_URL"):
        bootstrap.create_application(config)


def test_start_application_uses_configured_interval(config, monkeypatch):
    application = Mock()

    create_application = Mock(return_value=application)
    monkeypatch.setattr(
        bootstrap,
        "create_application",
        create_application,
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


def test_start_application_rejects_non_positive_interval(config, monkeypatch):
    config.fetch_interval_hours = 0

    monkeypatch.setattr(
        bootstrap,
        "create_application",
        Mock(return_value=Mock()),
    )

    with pytest.raises(ValueError, match="FETCH_INTERVAL_HOURS"):
        bootstrap.start_application(config)
