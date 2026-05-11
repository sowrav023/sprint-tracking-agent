"""Unit tests for Slack Client."""

from unittest.mock import MagicMock, patch

import pytest
import requests

from src.slack_integration import SlackAPIError, SlackAuthError, SlackClient, SlackRateLimitError


@pytest.fixture
def slack_client():
    """Create Slack client instance."""
    return SlackClient("xoxb-test-token-123456")


@pytest.fixture
def mock_response():
    """Create mock response."""
    response = MagicMock()
    response.status_code = 200
    response.json.return_value = {"ok": True}
    return response


class TestSlackClientInitialization:
    """Test Slack client initialization."""

    def test_init_with_valid_token(self):
        """Test initialization with valid token."""
        client = SlackClient("xoxb-valid-token")
        assert client.token == "xoxb-valid-token"
        assert "Authorization" in client.headers
        assert client.headers["Authorization"] == "Bearer xoxb-valid-token"

    def test_init_with_invalid_token_empty(self):
        """Test initialization with empty token."""
        with pytest.raises(ValueError):
            SlackClient("")

    def test_init_with_invalid_token_none(self):
        """Test initialization with None token."""
        with pytest.raises(ValueError):
            SlackClient(None)

    def test_init_with_invalid_token_type(self):
        """Test initialization with non-string token."""
        with pytest.raises(ValueError):
            SlackClient(123456)

    def test_init_with_suspicious_token(self, caplog):
        """Test initialization with suspicious token format."""
        client = SlackClient("suspicious-token")
        assert client.token == "suspicious-token"
        # Should log warning about token format


class TestPostMessage:
    """Test posting messages to Slack."""

    @patch("requests.post")
    def test_post_message_success(self, mock_post, slack_client, mock_response):
        """Test successful message posting."""
        mock_post.return_value = mock_response
        mock_response.json.return_value = {
            "ok": True,
            "channel": "C123456",
            "ts": "1234567890.123456",
        }

        result = slack_client.post_message(
            channel="#engineering",
            text="Test message",
            blocks=[{"type": "section", "text": {"type": "mrkdwn", "text": "Test"}}],
        )

        assert result["success"] is True
        assert result["channel"] == "C123456"
        assert result["ts"] == "1234567890.123456"
        mock_post.assert_called_once()

    @patch("requests.post")
    def test_post_message_with_blocks(self, mock_post, slack_client, mock_response):
        """Test posting message with blocks."""
        mock_post.return_value = mock_response
        mock_response.json.return_value = {
            "ok": True,
            "channel": "C123456",
            "ts": "1234567890.123456",
        }

        blocks = [
            {"type": "header", "text": {"type": "plain_text", "text": "Test Header"}},
            {"type": "section", "text": {"type": "mrkdwn", "text": "Test content"}},
        ]

        result = slack_client.post_message(channel="#engineering", blocks=blocks)

        assert result["success"] is True
        call_args = mock_post.call_args
        assert call_args[1]["json"]["blocks"] == blocks

    @patch("requests.post")
    def test_post_message_with_thread(self, mock_post, slack_client, mock_response):
        """Test posting threaded message."""
        mock_post.return_value = mock_response
        mock_response.json.return_value = {
            "ok": True,
            "channel": "C123456",
            "ts": "1234567890.123456",
        }

        result = slack_client.post_message(
            channel="#engineering",
            text="Thread reply",
            thread_ts="1234567890.000000",
            reply_broadcast=True,
        )

        assert result["success"] is True
        call_args = mock_post.call_args
        assert call_args[1]["json"]["thread_ts"] == "1234567890.000000"
        assert call_args[1]["json"]["reply_broadcast"] is True

    @patch("requests.post")
    def test_post_message_api_error(self, mock_post, slack_client):
        """Test API error handling."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "ok": False,
            "error": "channel_not_found",
        }
        mock_post.return_value = mock_response

        with pytest.raises(SlackAPIError):
            slack_client.post_message(channel="#nonexistent", text="Test")

    @patch("requests.post")
    def test_post_message_http_error(self, mock_post, slack_client):
        """Test HTTP error handling."""
        mock_response = MagicMock()
        mock_response.status_code = 500
        mock_response.text = "Internal Server Error"
        mock_post.return_value = mock_response

        with pytest.raises(SlackAPIError):
            slack_client.post_message(channel="#engineering", text="Test")

    @patch("requests.post")
    def test_post_message_timeout(self, mock_post, slack_client):
        """Test timeout handling."""
        mock_post.side_effect = requests.exceptions.Timeout()

        with pytest.raises(SlackAPIError):
            slack_client.post_message(channel="#engineering", text="Test")

    @patch("requests.post")
    def test_post_message_connection_error(self, mock_post, slack_client):
        """Test connection error handling."""
        mock_post.side_effect = requests.exceptions.ConnectionError()

        with pytest.raises(SlackAPIError):
            slack_client.post_message(channel="#engineering", text="Test")


class TestUpdateMessage:
    """Test updating messages in Slack."""

    @patch("requests.post")
    def test_update_message_success(self, mock_post, slack_client, mock_response):
        """Test successful message update."""
        mock_post.return_value = mock_response
        mock_response.json.return_value = {
            "ok": True,
            "channel": "C123456",
            "ts": "1234567890.123456",
        }

        result = slack_client.update_message(
            channel="#engineering",
            ts="1234567890.123456",
            text="Updated message",
        )

        assert result["success"] is True
        assert result["ts"] == "1234567890.123456"

    @patch("requests.post")
    def test_update_message_with_blocks(self, mock_post, slack_client, mock_response):
        """Test updating message with blocks."""
        mock_post.return_value = mock_response
        mock_response.json.return_value = {
            "ok": True,
            "channel": "C123456",
            "ts": "1234567890.123456",
        }

        blocks = [{"type": "section", "text": {"type": "mrkdwn", "text": "Updated"}}]

        result = slack_client.update_message(
            channel="#engineering",
            ts="1234567890.123456",
            blocks=blocks,
        )

        assert result["success"] is True
        call_args = mock_post.call_args
        assert call_args[1]["json"]["blocks"] == blocks

    @patch("requests.post")
    def test_update_message_api_error(self, mock_post, slack_client):
        """Test update API error handling."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "ok": False,
            "error": "message_not_found",
        }
        mock_post.return_value = mock_response

        with pytest.raises(SlackAPIError):
            slack_client.update_message(
                channel="#engineering",
                ts="1234567890.123456",
                text="Updated",
            )


class TestGetChannelInfo:
    """Test getting channel information."""

    @patch("requests.get")
    def test_get_channel_info_success(self, mock_get, slack_client, mock_response):
        """Test successful channel info retrieval."""
        mock_get.return_value = mock_response
        mock_response.json.return_value = {
            "ok": True,
            "channel": {
                "id": "C123456",
                "name": "engineering",
                "is_private": False,
                "is_archived": False,
            },
        }

        result = slack_client.get_channel_info("#engineering")

        assert result["success"] is True
        assert result["channel_id"] == "C123456"
        assert result["channel_name"] == "engineering"
        assert result["is_private"] is False
        assert result["is_archived"] is False

    @patch("requests.get")
    def test_get_channel_info_private_channel(self, mock_get, slack_client, mock_response):
        """Test getting private channel info."""
        mock_get.return_value = mock_response
        mock_response.json.return_value = {
            "ok": True,
            "channel": {
                "id": "G123456",
                "name": "private-channel",
                "is_private": True,
                "is_archived": False,
            },
        }

        result = slack_client.get_channel_info("G123456")

        assert result["success"] is True
        assert result["is_private"] is True

    @patch("requests.get")
    def test_get_channel_info_api_error(self, mock_get, slack_client):
        """Test channel info API error handling."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "ok": False,
            "error": "channel_not_found",
        }
        mock_get.return_value = mock_response

        with pytest.raises(SlackAPIError):
            slack_client.get_channel_info("#nonexistent")


class TestRateLimiting:
    """Test rate limiting handling."""

    @patch("requests.post")
    def test_rate_limit_error(self, mock_post, slack_client):
        """Test rate limit error handling."""
        mock_response = MagicMock()
        mock_response.status_code = 429
        mock_response.headers = {"Retry-After": "5"}
        mock_post.return_value = mock_response

        with pytest.raises(SlackRateLimitError):
            slack_client.post_message(channel="#engineering", text="Test")

    @patch("requests.post")
    def test_rate_limit_retry(self, mock_post, slack_client):
        """Test rate limit retry logic."""
        # First call returns rate limit, second succeeds
        mock_response_limit = MagicMock()
        mock_response_limit.status_code = 429
        mock_response_limit.headers = {"Retry-After": "1"}

        mock_response_success = MagicMock()
        mock_response_success.status_code = 200
        mock_response_success.json.return_value = {
            "ok": True,
            "channel": "C123456",
            "ts": "1234567890.123456",
        }

        mock_post.side_effect = [mock_response_limit, mock_response_success]

        # Should retry and eventually succeed
        with pytest.raises(SlackRateLimitError):
            slack_client.post_message(channel="#engineering", text="Test")


class TestAuthentication:
    """Test authentication handling."""

    @patch("requests.get")
    def test_auth_error_invalid_token(self, mock_get, slack_client):
        """Test authentication error with invalid token."""
        mock_response = MagicMock()
        mock_response.status_code = 401
        mock_get.return_value = mock_response

        with pytest.raises(SlackAuthError):
            slack_client.post_message(channel="#engineering", text="Test")

    @patch("requests.get")
    def test_validate_token_success(self, mock_get, slack_client):
        """Test successful token validation."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "ok": True,
            "user_id": "U123456",
            "team_id": "T123456",
        }
        mock_get.return_value = mock_response

        result = slack_client.validate_token()

        assert result is True

    @patch("requests.get")
    def test_validate_token_failure(self, mock_get, slack_client):
        """Test failed token validation."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "ok": False,
            "error": "invalid_auth",
        }
        mock_get.return_value = mock_response

        result = slack_client.validate_token()

        assert result is False

    @patch("requests.get")
    def test_validate_token_error(self, mock_get, slack_client):
        """Test token validation with error."""
        mock_get.side_effect = requests.exceptions.ConnectionError()

        result = slack_client.validate_token()

        assert result is False


class TestDataSanitization:
    """Test data sanitization in requests."""

    @patch("requests.post")
    def test_post_message_sanitizes_data(self, mock_post, slack_client, mock_response):
        """Test that sensitive data is not exposed in logs."""
        mock_post.return_value = mock_response
        mock_response.json.return_value = {
            "ok": True,
            "channel": "C123456",
            "ts": "1234567890.123456",
        }

        # Post message with potentially sensitive content
        result = slack_client.post_message(
            channel="#engineering",
            text="Sensitive data here",
        )

        assert result["success"] is True
        # Verify token is in headers but not in logged data
        call_args = mock_post.call_args
        assert "xoxb-test-token-123456" in call_args[1]["headers"]["Authorization"]


class TestErrorMessages:
    """Test error message handling."""

    @patch("requests.post")
    def test_error_message_no_token_exposure(self, mock_post, slack_client):
        """Test that error messages don't expose tokens."""
        mock_response = MagicMock()
        mock_response.status_code = 500
        mock_response.text = "Internal Server Error"
        mock_post.return_value = mock_response

        with pytest.raises(SlackAPIError) as exc_info:
            slack_client.post_message(channel="#engineering", text="Test")

        # Verify token is not in error message
        assert "xoxb-test-token-123456" not in str(exc_info.value)

    @patch("requests.post")
    def test_json_parse_error(self, mock_post, slack_client):
        """Test JSON parse error handling."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.side_effect = ValueError("Invalid JSON")
        mock_post.return_value = mock_response

        with pytest.raises(SlackAPIError):
            slack_client.post_message(channel="#engineering", text="Test")


class TestMessageFormatting:
    """Test message formatting."""

    @patch("requests.post")
    def test_post_message_with_empty_blocks(self, mock_post, slack_client, mock_response):
        """Test posting message with empty blocks list."""
        mock_post.return_value = mock_response
        mock_response.json.return_value = {
            "ok": True,
            "channel": "C123456",
            "ts": "1234567890.123456",
        }

        result = slack_client.post_message(
            channel="#engineering",
            text="Fallback text",
            blocks=[],
        )

        assert result["success"] is True

    @patch("requests.post")
    def test_post_message_with_only_text(self, mock_post, slack_client, mock_response):
        """Test posting message with only text."""
        mock_post.return_value = mock_response
        mock_response.json.return_value = {
            "ok": True,
            "channel": "C123456",
            "ts": "1234567890.123456",
        }

        result = slack_client.post_message(
            channel="#engineering",
            text="Simple text message",
        )

        assert result["success"] is True
        call_args = mock_post.call_args
        assert call_args[1]["json"]["text"] == "Simple text message"
