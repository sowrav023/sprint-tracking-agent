"""Unit tests for message sanitization."""

import pytest

from src.slack_integration.message_sanitizer import MessageSanitizer


class TestMessageSanitizerText:
    """Test text sanitization."""

    def test_sanitize_text_with_token(self) -> None:
        """Test sanitizing text with token."""
        text = "Bearer xoxb-1234567890-1234567890-abcdefghijklmnop"
        sanitized = MessageSanitizer.sanitize_text(text)

        assert "xoxb-" not in sanitized
        assert "***" in sanitized

    def test_sanitize_text_with_password(self) -> None:
        """Test sanitizing text with password."""
        text = "password=secret123"
        sanitized = MessageSanitizer.sanitize_text(text)

        assert "secret123" not in sanitized
        assert "***" in sanitized

    def test_sanitize_text_with_api_key(self) -> None:
        """Test sanitizing text with API key."""
        text = "api_key=sk-1234567890abcdefghijklmnop"
        sanitized = MessageSanitizer.sanitize_text(text)

        assert "sk-" not in sanitized
        assert "***" in sanitized

    def test_sanitize_text_with_authorization_header(self) -> None:
        """Test sanitizing text with authorization header."""
        text = "Authorization: Bearer token123"
        sanitized = MessageSanitizer.sanitize_text(text)

        assert "token123" not in sanitized
        assert "***" in sanitized

    def test_sanitize_text_with_xoxp_token(self) -> None:
        """Test sanitizing text with xoxp token."""
        text = "xoxp-1234567890-1234567890-abcdefghijklmnop"
        sanitized = MessageSanitizer.sanitize_text(text)

        assert "xoxp-" not in sanitized
        assert "***" in sanitized

    def test_sanitize_text_with_xoxo_token(self) -> None:
        """Test sanitizing text with xoxo token."""
        text = "xoxo-1234567890-1234567890-abcdefghijklmnop"
        sanitized = MessageSanitizer.sanitize_text(text)

        assert "xoxo-" not in sanitized
        assert "***" in sanitized

    def test_sanitize_text_empty(self) -> None:
        """Test sanitizing empty text."""
        text = ""
        sanitized = MessageSanitizer.sanitize_text(text)

        assert sanitized == ""

    def test_sanitize_text_none(self) -> None:
        """Test sanitizing None text."""
        text = None
        sanitized = MessageSanitizer.sanitize_text(text)

        assert sanitized is None

    def test_sanitize_text_no_sensitive_data(self) -> None:
        """Test sanitizing text without sensitive data."""
        text = "This is a normal message"
        sanitized = MessageSanitizer.sanitize_text(text)

        assert sanitized == text

    def test_sanitize_text_multiple_tokens(self) -> None:
        """Test sanitizing text with multiple tokens."""
        text = "Token 1: xoxb-123 and Token 2: xoxp-456"
        sanitized = MessageSanitizer.sanitize_text(text)

        assert "xoxb-" not in sanitized
        assert "xoxp-" not in sanitized
        assert sanitized.count("***") >= 2


class TestMessageSanitizerDict:
    """Test dictionary sanitization."""

    def test_sanitize_dict_with_token(self) -> None:
        """Test sanitizing dictionary with token."""
        data = {"token": "xoxb-1234567890-1234567890-abcdefghijklmnop", "name": "test"}
        sanitized = MessageSanitizer.sanitize_dict(data)

        assert sanitized["token"] == "***"
        assert sanitized["name"] == "test"

    def test_sanitize_dict_with_password(self) -> None:
        """Test sanitizing dictionary with password."""
        data = {"password": "secret123", "username": "user"}
        sanitized = MessageSanitizer.sanitize_dict(data)

        assert sanitized["password"] == "***"
        assert sanitized["username"] == "user"

    def test_sanitize_dict_with_nested_dict(self) -> None:
        """Test sanitizing nested dictionary."""
        data = {
            "user": {"name": "John", "token": "xoxb-123"},
            "config": {"api_key": "sk-456"},
        }
        sanitized = MessageSanitizer.sanitize_dict(data)

        assert sanitized["user"]["token"] == "***"
        assert sanitized["config"]["api_key"] == "***"
        assert sanitized["user"]["name"] == "John"

    def test_sanitize_dict_with_list(self) -> None:
        """Test sanitizing dictionary with list."""
        data = {
            "tokens": [
                {"token": "xoxb-123"},
                {"token": "xoxb-456"},
            ]
        }
        sanitized = MessageSanitizer.sanitize_dict(data)

        assert sanitized["tokens"][0]["token"] == "***"
        assert sanitized["tokens"][1]["token"] == "***"

    def test_sanitize_dict_empty(self) -> None:
        """Test sanitizing empty dictionary."""
        data = {}
        sanitized = MessageSanitizer.sanitize_dict(data)

        assert sanitized == {}

    def test_sanitize_dict_none(self) -> None:
        """Test sanitizing None dictionary."""
        data = None
        sanitized = MessageSanitizer.sanitize_dict(data)

        assert sanitized is None

    def test_sanitize_dict_case_insensitive(self) -> None:
        """Test that sanitization is case-insensitive."""
        data = {"TOKEN": "xoxb-123", "Password": "secret", "API_KEY": "sk-456"}
        sanitized = MessageSanitizer.sanitize_dict(data)

        assert sanitized["TOKEN"] == "***"
        assert sanitized["Password"] == "***"
        assert sanitized["API_KEY"] == "***"


class TestMessageSanitizerBlocks:
    """Test Slack block sanitization."""

    def test_sanitize_blocks_with_token_in_text(self) -> None:
        """Test sanitizing blocks with token in text."""
        blocks = [
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": "Token: xoxb-1234567890-1234567890-abcdefghijklmnop",
                },
            }
        ]
        sanitized = MessageSanitizer.sanitize_blocks(blocks)

        assert "xoxb-" not in str(sanitized)
        assert "***" in str(sanitized)

    def test_sanitize_blocks_empty(self) -> None:
        """Test sanitizing empty blocks."""
        blocks = []
        sanitized = MessageSanitizer.sanitize_blocks(blocks)

        assert sanitized == []

    def test_sanitize_blocks_none(self) -> None:
        """Test sanitizing None blocks."""
        blocks = None
        sanitized = MessageSanitizer.sanitize_blocks(blocks)

        assert sanitized is None

    def test_sanitize_blocks_nested(self) -> None:
        """Test sanitizing nested blocks."""
        blocks = [
            {
                "type": "section",
                "fields": [
                    {"type": "mrkdwn", "text": "Token: xoxb-123"},
                    {"type": "mrkdwn", "text": "Password: secret"},
                ],
            }
        ]
        sanitized = MessageSanitizer.sanitize_blocks(blocks)

        assert "xoxb-" not in str(sanitized)
        assert "secret" not in str(sanitized)


class TestMessageSanitizerAddAttribution:
    """Test adding timestamp and attribution."""

    def test_add_timestamp_and_attribution(self) -> None:
        """Test adding timestamp and attribution."""
        blocks = [{"type": "section", "text": {"type": "mrkdwn", "text": "Test"}}]
        result = MessageSanitizer.add_timestamp_and_attribution(blocks)

        assert len(result) == 2
        assert result[-1]["type"] == "context"
        assert "Generated by" in str(result[-1])

    def test_add_timestamp_and_attribution_custom_source(self) -> None:
        """Test adding timestamp with custom source."""
        blocks = [{"type": "section", "text": {"type": "mrkdwn", "text": "Test"}}]
        result = MessageSanitizer.add_timestamp_and_attribution(blocks, source="Custom Source")

        assert "Custom Source" in str(result[-1])

    def test_add_timestamp_and_attribution_empty(self) -> None:
        """Test adding timestamp to empty blocks."""
        blocks = []
        result = MessageSanitizer.add_timestamp_and_attribution(blocks)

        assert result == []

    def test_add_timestamp_and_attribution_none(self) -> None:
        """Test adding timestamp to None blocks."""
        blocks = None
        result = MessageSanitizer.add_timestamp_and_attribution(blocks)

        assert result is None


class TestMessageSanitizerSanitizeMessage:
    """Test complete message sanitization."""

    def test_sanitize_message_with_text_and_blocks(self) -> None:
        """Test sanitizing complete message."""
        text = "Token: xoxb-123"
        blocks = [
            {
                "type": "section",
                "text": {"type": "mrkdwn", "text": "Password: secret"},
            }
        ]

        result = MessageSanitizer.sanitize_message(text=text, blocks=blocks)

        assert "xoxb-" not in result["text"]
        assert "secret" not in str(result["blocks"])
        assert "***" in result["text"]

    def test_sanitize_message_with_attribution(self) -> None:
        """Test sanitizing message with attribution."""
        text = "Test message"
        blocks = [{"type": "section", "text": {"type": "mrkdwn", "text": "Test"}}]

        result = MessageSanitizer.sanitize_message(
            text=text, blocks=blocks, add_attribution=True
        )

        assert len(result["blocks"]) == 2
        assert result["blocks"][-1]["type"] == "context"

    def test_sanitize_message_without_attribution(self) -> None:
        """Test sanitizing message without attribution."""
        text = "Test message"
        blocks = [{"type": "section", "text": {"type": "mrkdwn", "text": "Test"}}]

        result = MessageSanitizer.sanitize_message(
            text=text, blocks=blocks, add_attribution=False
        )

        assert len(result["blocks"]) == 1

    def test_sanitize_message_text_only(self) -> None:
        """Test sanitizing text-only message."""
        text = "Token: xoxb-123"

        result = MessageSanitizer.sanitize_message(text=text)

        assert "xoxb-" not in result["text"]
        assert result["blocks"] is None

    def test_sanitize_message_blocks_only(self) -> None:
        """Test sanitizing blocks-only message."""
        blocks = [
            {
                "type": "section",
                "text": {"type": "mrkdwn", "text": "Token: xoxb-123"},
            }
        ]

        result = MessageSanitizer.sanitize_message(blocks=blocks)

        assert result["text"] is None
        assert "xoxb-" not in str(result["blocks"])


class TestMessageSanitizerValidateSafety:
    """Test message safety validation."""

    def test_validate_message_safety_safe_text(self) -> None:
        """Test validating safe text."""
        text = "This is a safe message"

        result = MessageSanitizer.validate_message_safety(text=text)

        assert result["is_safe"] is True
        assert len(result["issues"]) == 0

    def test_validate_message_safety_unsafe_text(self) -> None:
        """Test validating unsafe text."""
        text = "Token: xoxb-1234567890-1234567890-abcdefghijklmnop"

        result = MessageSanitizer.validate_message_safety(text=text)

        assert result["is_safe"] is False
        assert len(result["issues"]) > 0

    def test_validate_message_safety_safe_blocks(self) -> None:
        """Test validating safe blocks."""
        blocks = [
            {
                "type": "section",
                "text": {"type": "mrkdwn", "text": "Safe message"},
            }
        ]

        result = MessageSanitizer.validate_message_safety(blocks=blocks)

        assert result["is_safe"] is True

    def test_validate_message_safety_unsafe_blocks(self) -> None:
        """Test validating unsafe blocks."""
        blocks = [
            {
                "type": "section",
                "text": {"type": "mrkdwn", "text": "Token: xoxb-123"},
            }
        ]

        result = MessageSanitizer.validate_message_safety(blocks=blocks)

        assert result["is_safe"] is False
        assert len(result["issues"]) > 0

    def test_validate_message_safety_multiple_issues(self) -> None:
        """Test validating message with multiple issues."""
        text = "Token: xoxb-123 and password: secret"
        blocks = [
            {
                "type": "section",
                "text": {"type": "mrkdwn", "text": "API key: sk-456"},
            }
        ]

        result = MessageSanitizer.validate_message_safety(text=text, blocks=blocks)

        assert result["is_safe"] is False
        assert len(result["issues"]) > 0

    def test_validate_message_safety_empty(self) -> None:
        """Test validating empty message."""
        result = MessageSanitizer.validate_message_safety()

        assert result["is_safe"] is True
        assert len(result["issues"]) == 0
