import pytest
from pydantic import ValidationError

from src.config import Settings, load_config, get_config, reset_config


@pytest.fixture
def valid_settings():
    return {
        "jira_url": "https://example.atlassian.net",
        "jira_email": "test@example.com",
        "jira_token": "dummy-token",
        "jira_board_ids": ["1001", "1002"],
    }


def test_settings_load_successfully(valid_settings):
    settings = Settings(_env_file=None, **valid_settings)

    assert settings.jira_url == valid_settings["jira_url"]
    assert settings.jira_board_ids == ["1001", "1002"]


def test_parse_comma_separated_board_ids(valid_settings):
    valid_settings["jira_board_ids"] = "1001, 1002, 1003"

    settings = Settings(_env_file=None, **valid_settings)

    assert settings.jira_board_ids == ["1001", "1002", "1003"]


def test_parse_email_recipients(valid_settings):
    valid_settings["email_recipients"] = "one@example.com, two@example.com"

    settings = Settings(_env_file=None, **valid_settings)

    assert settings.email_recipients == [
        "one@example.com",
        "two@example.com",
    ]


def test_default_integrations_are_disabled(valid_settings):
    settings = Settings(_env_file=None, **valid_settings)

    assert settings.gmail_enabled is False
    assert settings.teams_enabled is False


@pytest.mark.parametrize("invalid_time", ["25:00", "12:60", "abc", "9:00"])
def test_invalid_standup_time(invalid_time, valid_settings):
    valid_settings["standup_time"] = invalid_time

    with pytest.raises(ValidationError):
        Settings(_env_file=None, **valid_settings)


def test_invalid_log_level(valid_settings):
    valid_settings["log_level"] = "INVALID"

    with pytest.raises(ValidationError):
        Settings(_env_file=None, **valid_settings)


def test_create_directories(tmp_path, valid_settings):
    settings = Settings(
        _env_file=None,
        **valid_settings,
        state_storage_path=str(tmp_path / "state"),
        history_storage_path=str(tmp_path / "history"),
        audit_storage_path=str(tmp_path / "audit"),
        log_path=str(tmp_path / "logs"),
    )

    settings.create_directories()

    assert (tmp_path / "state").is_dir()
    assert (tmp_path / "history").is_dir()
    assert (tmp_path / "audit").is_dir()
    assert (tmp_path / "logs").is_dir()


def test_load_config_creates_directories(tmp_path, monkeypatch, valid_settings):
    monkeypatch.chdir(tmp_path)

    monkeypatch.setenv("JIRA_URL", valid_settings["jira_url"])
    monkeypatch.setenv("JIRA_EMAIL", valid_settings["jira_email"])
    monkeypatch.setenv("JIRA_TOKEN", valid_settings["jira_token"])
    monkeypatch.setenv("JIRA_BOARD_IDS", '["1001", "1002"]')

    settings = load_config()

    assert settings.jira_board_ids == ["1001", "1002"]
    assert (tmp_path / "data" / "state").is_dir()


def test_get_config_caches_instance(monkeypatch, valid_settings):
    import src.config as config

    reset_config()

    settings = Settings(_env_file=None, **valid_settings)
    monkeypatch.setattr(config, "load_config", lambda: settings)

    first = get_config()
    second = get_config()

    assert first is second

    reset_config()

@pytest.mark.parametrize(
    "field,value",
    [
        ("max_concurrent_boards", 0),
        ("max_concurrent_boards", 101),
        ("request_timeout_seconds", 0),
        ("request_timeout_seconds", 301),
        ("max_retries", -1),
        ("max_retries", 11),
        ("retry_backoff_factor", 0),
        ("retry_backoff_factor", -1),
        ("retry_backoff_factor", 11),
    ],
)
def test_invalid_performance_configuration(field, value, valid_settings):
    valid_settings[field] = value

    with pytest.raises(ValidationError):
        Settings(_env_file=None, **valid_settings)