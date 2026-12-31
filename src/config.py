"""Configuration management for Sprint Tracking Agent."""

from pathlib import Path
from typing import List, Optional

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
    jira_email: str = Field(
        ...,
        description="Atlassian account email for Jira Cloud authentication",
    )
    jira_token: str = Field(..., description="Jira API token")
    jira_board_ids: List[str] = Field(..., description="Comma-separated list of Jira board IDs")

    # Slack Configuration
    slack_token: Optional[str] = Field(
        default=None,
        description="Slack bot token (optional)",
    )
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

    # Microsoft Teams Configuration
    teams_webhook_url: Optional[str] = Field(
        default=None,
        description="Microsoft Teams Workflows webhook URL",
    )
    teams_enabled: bool = Field(
        default=False,
        description="Enable Microsoft Teams notifications",
    )

    # Gmail Email Notification Configuration
    gmail_enabled: bool = Field(
        default=False,
        description="Enable Gmail email notifications",
    )
    gmail_address: Optional[str] = Field(
        default=None,
        description="Gmail sender address",
    )
    gmail_app_password: Optional[str] = Field(
        default=None,
        description="Gmail App Password (stored only in .env)",
    )
    email_recipients: List[str] = Field(
        default_factory=list,
        description="Comma-separated email recipients",
    )
    smtp_host: str = Field(
        default="smtp.gmail.com",
        description="SMTP server hostname",
    )
    smtp_port: int = Field(
        default=587,
        description="SMTP server port",
    )
    # Scheduling Configuration
    standup_time: str = Field(default="09:00", description="Time to generate daily standup (HH:MM)")
    standup_timezone: str = Field(default="UTC", description="Timezone for scheduling")
    fetch_interval_hours: int = Field(default=1, description="Interval for fetching sprint data")
    alert_check_interval_minutes: int = Field(default=15, description="Interval for checking alerts")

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
        # Performance Configuration
    max_concurrent_boards: int = Field(
        default=10,
        ge=1,
        le=100,
        description="Max concurrent board fetches",
    )
    request_timeout_seconds: int = Field(
        default=30,
        ge=1,
        le=300,
        description="HTTP request timeout",
    )
    max_retries: int = Field(
        default=3,
        ge=0,
        le=10,
        description="Max API retry attempts",
    )
    retry_backoff_factor: float = Field(
        default=2.0,
        gt=0,
        le=10,
        description="Exponential backoff factor",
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

    @field_validator("email_recipients", mode="before")
    @classmethod
    def parse_email_recipients(cls, value):
        """Parse comma-separated email recipients."""
        if isinstance(value, list):
            return value
        if isinstance(value, str):
            if not value.strip():
                return []
            return [
                item.strip()
                for item in value.split(",")
                if item.strip()
            ]
        return value

    @field_validator("standup_time")
    @classmethod
    def validate_time_format(cls, value: str) -> str:
        """Validate time format HH:MM."""
        try:
            if (
                len(value) != 5
                or value[2] != ":"
                or not value[:2].isdigit()
                or not value[3:].isdigit()
            ):
                raise ValueError("Time must be in HH:MM format")

            hour = int(value[:2])
            minute = int(value[3:])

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
