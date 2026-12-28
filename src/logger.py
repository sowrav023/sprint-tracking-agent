"""Logging infrastructure with data sanitization."""

from __future__ import annotations

import logging
import logging.handlers
import re
import sys
from pathlib import Path
from typing import Any, Dict, Optional

from src.config import get_config


class SanitizingFormatter(logging.Formatter):
    """Custom formatter that sanitizes sensitive information from logs."""

    PATTERNS = [
        # Microsoft Teams / Power Automate webhook URLs
        (
            r"https?://[^\s'\"<>]*(?:logic\.azure\.com|powerautomate\.com|powerplatform\.com|webhook\.office\.com)[^\s'\"<>]*",
            "[REDACTED_WEBHOOK_URL]",
        ),
        # Webhook URL configuration values
        (
            r"webhook[_-]?url['\"]?\s*[:=]\s*['\"]?([^\s'\"},]+)",
            "webhook_url=***",
        ),
        # Authorization headers and bearer tokens
        (r"authorization['\"]?\s*[:=]\s*['\"]?Bearer\s+[^\s]+", "Bearer ***"),
        (r"(Bearer)\s+[A-Za-z0-9\-\._~\+\/]+=*", r"\1 ***"),
        # Slack tokens
        (r"xox[baprs]-[A-Za-z0-9-]+", "***"),
        (r"xoxo-[A-Za-z0-9-]+", "***"),
        # Generic credentials
        (r"token['\"]?\s*[:=]\s*['\"]?([^'\"}\s]+)", "token=***"),
        (r"password['\"]?\s*[:=]\s*['\"]?([^'\"}\s]+)", "password=***"),
        (r"api[_-]?key['\"]?\s*[:=]\s*['\"]?([^'\"}\s]+)", "api_key=***"),
        (r"authorization['\"]?\s*[:=]\s*['\"]?([^'\"}\s]+)", "authorization=***"),
    ]

    @staticmethod
    def sanitize_dict(data: Dict[str, Any]) -> Dict[str, Any]:
        sensitive_keys = {
            "token", "password", "api_key", "secret", "authorization",
            "jira_token", "slack_token", "github_token", "confluence_token",
            "teams_webhook_url", "webhook_url",
        }

        sanitized: Dict[str, Any] = {}

        for key, value in data.items():
            if key.lower() in sensitive_keys:
                sanitized[key] = "***"
            elif isinstance(value, dict):
                sanitized[key] = SanitizingFormatter.sanitize_dict(value)
            elif isinstance(value, list):
                sanitized[key] = [
                    SanitizingFormatter.sanitize_dict(item)
                    if isinstance(item, dict) else item
                    for item in value
                ]
            else:
                sanitized[key] = value

        return sanitized

    def format(self, record: logging.LogRecord) -> str:
        msg = super().format(record)
        for pattern, replacement in self.PATTERNS:
            msg = re.sub(pattern, replacement, msg, flags=re.IGNORECASE)
        return msg




class Logger:
    """Logger wrapper with component tracking and sanitization."""

    def __init__(self, name: str):
        self.logger = logging.getLogger(name)
        self.root_logger = logging.getLogger()
        self.component = name

        if self.root_logger.level > logging.DEBUG:
            self.root_logger.setLevel(logging.DEBUG)

    def debug(self, message: str, **kwargs: Any) -> None:
        self.root_logger.debug(self._format_message(message, kwargs))

    def info(self, message: str, **kwargs: Any) -> None:
        self.root_logger.info(self._format_message(message, kwargs))

    def warning(self, message: str, **kwargs: Any) -> None:
        self.root_logger.warning(self._format_message(message, kwargs))

    def error(self, message: str, **kwargs: Any) -> None:
        self.root_logger.error(self._format_message(message, kwargs))

    def critical(self, message: str, **kwargs: Any) -> None:
        self.root_logger.critical(self._format_message(message, kwargs))

    def exception(self, message: str, **kwargs: Any) -> None:
        self.root_logger.exception(self._format_message(message, kwargs))

    def _format_message(self, message: str, context: Dict[str, Any]) -> str:
        if context:
            sanitized_context = SanitizingFormatter.sanitize_dict(context)
            return f"{message} | {sanitized_context}"
        return message


def setup_logging(config: Optional[Any] = None) -> logging.Logger:
    """Set up logging infrastructure."""
    if config is None:
        config = get_config()

    log_path = Path(config.log_path)
    log_path.mkdir(parents=True, exist_ok=True)

    root_logger = logging.getLogger()
    level = getattr(logging, config.log_level.upper(), logging.INFO)
    root_logger.setLevel(level)

    for handler in root_logger.handlers[:]:
        root_logger.removeHandler(handler)

    formatter = SanitizingFormatter(
        fmt="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(level)
    console_handler.setFormatter(formatter)
    root_logger.addHandler(console_handler)

    file_handler = logging.handlers.RotatingFileHandler(
        log_path / "sprint_tracking_agent.log",
        maxBytes=10 * 1024 * 1024,
        backupCount=5,
    )
    file_handler.setLevel(level)
    file_handler.setFormatter(formatter)
    root_logger.addHandler(file_handler)

    error_handler = logging.handlers.RotatingFileHandler(
        log_path / "sprint_tracking_agent_error.log",
        maxBytes=10 * 1024 * 1024,
        backupCount=5,
    )
    error_handler.setLevel(logging.ERROR)
    error_handler.setFormatter(formatter)
    root_logger.addHandler(error_handler)

    return root_logger


def get_logger(name: str) -> Logger:
    return Logger(name)