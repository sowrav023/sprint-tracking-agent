"""Configuration management for Sprint Tracking Agent."""

from pathlib import Path
from typing import List, Optional

from dotenv import load_dotenv
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables and config files."""

    model_config = SettingsConfigDict(
        env_file=".env",
        case_sensitive=False,
        extra="ignore",
    )

    # Jira Configuration
    jira_url: str = Field(..., description="Jira Cloud instance URL")
    jira_token: str = Field(..., description="Jira API token")
    jira_board_ids: List[str] = Field(..., description="Comma-separated list of Jira board IDs")

    # Slack Configuration
    slack_token: str = Field(..., description="Slack bot token")
    slack_channel_standup: str = Field(
        default="#engineering",
        description="Slack channel for daily standup reports",
    )
    slack_channel_alerts: str = Field(
        default="#alerts",
        description="Slack channel for alerts",
    )
    slack_oncall_team: Optional[str] = Field(
        default=None,
        description="Slack team/user to mention for critical alerts",
    )

    # Scheduling Configuration
    standup_time: str = Field(
        default="09:00",
        description="Time to generate daily standup (HH:MM)",
    )
    standup_timezone: str = Field(default="UTC", description="Timezone for scheduling")
    fetch_interval_hours: int = Field(default=1, description="Interval for fetching sprint data")
    alert_check_interval_minutes: int = Field(
        default=15,
        description="Interval for checking alerts",
    )

    # Optional Integrations
    github_token: Optional[str] = Field(default=None, description="GitHub API token")
    github_enabled: bool = Field(default=False, description="Enable GitHub integration")
    confluence_url: Optional[str] = Field(default=None, description="Confluence instance URL")
    confluence_token: Optional[str] = Field(default=None, description="Confluence API token")
    confluence_enabled: bool = Field(default=False, description="Enable Confluence integration")

    # System Configuration
    log_level: str = Field(default="INFO", description="Logging level")
    state_storage_path: str = Field(default="./data/state", description="Path for state storage")
    history_storage_path: str = Field(default="./data/history", description="Path for history storage")
    audit_storage_path: str = Field(default="./data/audit", description="Path for audit trail")
    log_path: str = Field(default="./logs", description="Path for log files")

    # Performance Configuration
    max_concurrent_boards: int = Field(default=10, description="Max concurrent board fetches")
    request_timeout_seconds: int = Field(default=30, description="HTTP request timeout")
    max_retries: int = Field(default=3, description="Max API retry attempts")
    retry_backoff_factor: float = Field(default=2.0, description="Exponential backoff factor")

    @classmethod
    def settings_customise_sources(
        cls,
        settings_cls,
        init_settings,
        env_settings,
        dotenv_settings,
        file_secret_settings,
    ):
        """Customize settings sources to preprocess env vars before parsing."""

        def custom_env_settings():
            data = env_settings()

            if "jira_board_ids" in data and isinstance(data["jira_board_ids"], str):
                value = data["jira_board_ids"].strip()
                data["jira_board_ids"] = [
                    item.strip() for item in value.split(",") if item.strip()
                ]

            return data

        return (
            init_settings,
            custom_env_settings,
            dotenv_settings,
            file_secret_settings,
        )

    @field_validator("jira_board_ids", mode="before")
    @classmethod
    def parse_jira_board_ids(cls, value):
        """Parse comma-separated board IDs."""
        if isinstance(value, list):
            return value
        if isinstance(value, str):
            if not value.strip():
                return []
            return [item.strip() for item in value.split(",") if item.strip()]
        return value

    @field_validator("standup_time")
    @classmethod
    def validate_time_format(cls, value: str) -> str:
        """Validate time format HH:MM."""
        try:
            parts = value.split(":")
            if len(parts) != 2:
                raise ValueError("Time must be in HH:MM format")

            hour, minute = int(parts[0]), int(parts[1])

            if not (0 <= hour < 24 and 0 <= minute < 60):
                raise ValueError("Invalid hour or minute")

            return value
        except (ValueError, AttributeError) as e:
            raise ValueError(f"Invalid time format: {e}") from e

    @field_validator("log_level")
    @classmethod
    def validate_log_level(cls, value: str) -> str:
        """Validate log level."""
        valid_levels = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}
        value = value.upper()

        if value not in valid_levels:
            raise ValueError(f"Log level must be one of {valid_levels}")

        return value

    def get_board_ids(self) -> List[str]:
        """Get list of board IDs to monitor."""
        return self.jira_board_ids

    def create_directories(self) -> None:
        """Create required directories if they don't exist."""
        for path in [
            self.state_storage_path,
            self.history_storage_path,
            self.audit_storage_path,
            self.log_path,
        ]:
            Path(path).mkdir(parents=True, exist_ok=True)


def load_config() -> Settings:
    """Load configuration from environment variables and .env file."""
    env_file = Path(".env")
    if env_file.exists():
        load_dotenv(env_file)

    try:
        settings = Settings()
        settings.create_directories()
        return settings
    except Exception as e:
        raise RuntimeError(f"Failed to load configuration: {e}") from e


_config: Optional[Settings] = None


def get_config() -> Settings:
    """Get global config instance."""
    global _config
    if _config is None:
        _config = load_config()
    return _config


def reset_config() -> None:
    """Reset global config instance (for testing)."""
    global _config
    _config = None
    