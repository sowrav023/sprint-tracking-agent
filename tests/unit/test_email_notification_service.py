
from unittest.mock import MagicMock, patch

import pytest

from src.services.email_notification_service import (
    EmailNotificationService,
)


@pytest.fixture
def email_service():
    return EmailNotificationService(
        gmail_address="sender@gmail.com",
        app_password="test-app-password",
        recipients=["recipient@example.com"],
    )


@patch("src.services.email_notification_service.smtplib.SMTP_SSL")
def test_send_email_success(mock_smtp, email_service):
    server = mock_smtp.return_value.__enter__.return_value

    result = email_service.send_email(
        subject="Sprint Report",
        text_body="Sprint progress: 75%",
        html_body="<h1>Sprint Report</h1>",
    )
    assert result["success"] is True
    assert result["recipient_count"] == 1
    server.auth.assert_called_once_with(
    "LOGIN",
    server.auth_login,
    initial_response_ok=False,
    )
    server.auth.assert_called_once_with(
    "LOGIN",
    server.auth_login,
    initial_response_ok=False,
    )
    server.send_message.assert_called_once()

@patch("src.services.email_notification_service.smtplib.SMTP_SSL")
def test_send_email_without_html(mock_smtp, email_service):
    result = email_service.send_email(
        subject="Daily Update",
        text_body="Sprint update",
    )

    assert result["success"] is True

    message = mock_smtp.return_value.__enter__.return_value.send_message.call_args[0][0]
    assert message.get_content_type() == "text/plain"


@patch("src.services.email_notification_service.smtplib.SMTP_SSL")
def test_send_email_smtp_failure(mock_smtp, email_service):
    server = mock_smtp.return_value.__enter__.return_value
    server.send_message.side_effect = OSError("Connection failed")

    result = email_service.send_email(
        subject="Sprint Report",
        text_body="Test",
    )

    assert result["success"] is False
    assert result["error"] == "OSError"


def test_missing_gmail_address():
    with pytest.raises(ValueError, match="Gmail address"):
        EmailNotificationService(
            gmail_address="",
            app_password="password",
            recipients=["test@example.com"],
        )


def test_missing_recipients():
    with pytest.raises(ValueError, match="recipient"):
        EmailNotificationService(
            gmail_address="sender@gmail.com",
            app_password="password",
            recipients=[],
        )


def test_invalid_smtp_port():
    with pytest.raises(ValueError, match="SMTP port"):
        EmailNotificationService(
            gmail_address="sender@gmail.com",
            app_password="password",
            recipients=["test@example.com"],
            smtp_port=70000,
        )


@patch("src.services.email_notification_service.smtplib.SMTP_SSL")
def test_custom_recipient(mock_smtp, email_service):
    result = email_service.send_email(
        subject="Sprint Report",
        text_body="Test",
        recipients=["custom@example.com"],
    )

    assert result["success"] is True

    message = mock_smtp.return_value.__enter__.return_value.send_message.call_args[0][0]
    assert message["To"] == "custom@example.com"
