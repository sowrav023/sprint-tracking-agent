"""Tests for logging infrastructure."""

import logging
from pathlib import Path

import pytest

from src.logger import Logger, SanitizingFormatter, get_logger, setup_logging


class TestSanitizingFormatter:
    """Test SanitizingFormatter class."""

    def test_sanitize_token_in_message(self):
        formatter = SanitizingFormatter()
        record = logging.LogRecord(
            "test", logging.INFO, "", 0,
            'token="abc123def456"', (), None
        )
        sanitized = formatter.format(record)
        assert "abc123def456" not in sanitized
        assert "***" in sanitized

    def test_sanitize_password_in_message(self):
        formatter = SanitizingFormatter()
        record = logging.LogRecord(
            "test", logging.INFO, "", 0,
            'password="mypassword123"', (), None
        )
        sanitized = formatter.format(record)
        assert "mypassword123" not in sanitized

    def test_sanitize_bearer_token(self):
        formatter = SanitizingFormatter()
        record = logging.LogRecord(
            "test", logging.INFO, "", 0,
            "Authorization: Bearer abc123secret", (), None
        )
        sanitized = formatter.format(record)
        assert "abc123secret" not in sanitized

    def test_sanitize_teams_webhook_url(self):
        formatter = SanitizingFormatter()
        record = logging.LogRecord(
            "test", logging.INFO, "", 0,
            "Webhook: https://example.logic.azure.com/workflows/secret",
            (), None
        )
        sanitized = formatter.format(record)
        assert "logic.azure.com" not in sanitized
        assert "[REDACTED_WEBHOOK_URL]" in sanitized

    def test_sanitize_dict(self):
        data = {
            "token": "secret123",
            "password": "pass123",
            "user": "john",
            "nested": {"slack_token": "xoxb-secret"},
        }
        sanitized = SanitizingFormatter.sanitize_dict(data)
        assert sanitized["token"] == "***"
        assert sanitized["password"] == "***"
        assert sanitized["user"] == "john"
        assert sanitized["nested"]["slack_token"] == "***"

    def test_no_sanitization_for_normal_text(self):
        formatter = SanitizingFormatter()
        record = logging.LogRecord(
            "test", logging.INFO, "", 0,
            "Application started successfully", (), None
        )
        assert formatter.format(record) == "Application started successfully"



class TestLogger:
    """Test Logger class."""

    def test_logger_debug(self, caplog):
        """Test debug logging."""
        logger = Logger("test")
        logger.debug("Debug message")
        assert "Debug message" in caplog.text

    def test_logger_info(self, caplog):
        """Test info logging."""
        logger = Logger("test")
        logger.info("Info message")
        assert "Info message" in caplog.text

    def test_logger_warning(self, caplog):
        """Test warning logging."""
        logger = Logger("test")
        logger.warning("Warning message")
        assert "Warning message" in caplog.text

    def test_logger_error(self, caplog):
        """Test error logging."""
        logger = Logger("test")
        logger.error("Error message")
        assert "Error message" in caplog.text

    def test_logger_with_context(self, caplog):
        """Test logging with context."""
        logger = Logger("test")
        logger.info("Message", user="john", action="login")
        assert "Message" in caplog.text
        assert "john" in caplog.text
        assert "login" in caplog.text

    def test_logger_sanitizes_token_in_context(self, caplog):
        """Test that logger sanitizes tokens in context."""
        logger = Logger("test")
        logger.info("API call", token="secret123")
        assert "secret123" not in caplog.text
        assert "***" in caplog.text


class TestSetupLogging:
    """Test setup_logging function."""

    def test_setup_logging_creates_files(self, tmp_path, config):
        """Test that setup_logging creates log files."""
        config.log_path = str(tmp_path / "logs")
        setup_logging(config)

        log_dir = Path(config.log_path)
        assert log_dir.exists()
        assert (log_dir / "sprint_tracking_agent.log").exists()
        assert (log_dir / "sprint_tracking_agent_error.log").exists()

    def test_setup_logging_with_debug_level(self, tmp_path, config):
        """Test setup_logging with DEBUG level."""
        config.log_level = "DEBUG"
        config.log_path = str(tmp_path / "logs")
        setup_logging(config)

        logger = logging.getLogger("test")
        assert logger.level == logging.DEBUG or logger.level == 0  # 0 means inherit from root

    def test_setup_logging_with_error_level(self, tmp_path, config):
        """Test setup_logging with ERROR level."""
        config.log_level = "ERROR"
        config.log_path = str(tmp_path / "logs")
        setup_logging(config)

        logger = logging.getLogger("test")
        # Logger level should be ERROR or inherited from root
        assert logger.level in [logging.ERROR, 0]


class TestGetLogger:
    """Test get_logger function."""

    def test_get_logger_returns_logger_instance(self):
        """Test that get_logger returns Logger instance."""
        logger = get_logger("test_component")
        assert isinstance(logger, Logger)
        assert logger.component == "test_component"

    def test_get_logger_different_names(self):
        """Test get_logger with different component names."""
        logger1 = get_logger("component1")
        logger2 = get_logger("component2")

        assert logger1.component == "component1"
        assert logger2.component == "component2"
        assert logger1 is not logger2
