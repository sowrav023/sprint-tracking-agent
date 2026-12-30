
"""Gmail SMTP notification service."""

from email.message import EmailMessage
import smtplib
import ssl
from typing import List, Optional

from src.logger import get_logger

logger = get_logger(__name__)


class EmailNotificationService:
    """Send sprint reports and alerts through Gmail SMTP."""

    def __init__(
        self,
        gmail_address: str,
        app_password: str,
        recipients: List[str],
        smtp_host: str = "smtp.gmail.com",
        smtp_port: int = 587,
        timeout: int = 30,
    ):
        if not gmail_address or not app_password:
            raise ValueError("Gmail address and App Password are required")

        if not recipients:
            raise ValueError("At least one email recipient is required")

        if not 1 <= smtp_port <= 65535:
            raise ValueError("Invalid SMTP port")

        self.gmail_address = gmail_address
        self.app_password = app_password
        self.recipients = recipients
        self.smtp_host = smtp_host
        self.smtp_port = smtp_port
        self.timeout = timeout

    def send_email(
        self,
        subject: str,
        text_body: str,
        html_body: Optional[str] = None,
        recipients: Optional[List[str]] = None,
    ) -> dict:
        """Send a plain-text or HTML email."""

        destination = recipients or self.recipients

        if not destination:
            return {"success": False, "error": "No recipients configured"}

        message = EmailMessage()
        message["Subject"] = subject
        message["From"] = self.gmail_address
        message["To"] = ", ".join(destination)
        message.set_content(text_body)

        if html_body:
            message.add_alternative(html_body, subtype="html")

        try:
            context = ssl.create_default_context()

            with smtplib.SMTP_SSL(
                self.smtp_host,
                self.smtp_port,
                timeout=self.timeout,
                context=context,
            ) as server:
                server.ehlo()
                server.user = self.gmail_address
                server.password = self.app_password
                server.auth(
                    "LOGIN",
                    server.auth_login,
                    initial_response_ok=False,
                )
                server.send_message(message)

            logger.info("Email notification sent successfully")
            return {"success": True, "recipient_count": len(destination)}

        except (smtplib.SMTPException, OSError, TimeoutError) as exc:
            logger.error(
                "Email notification delivery failed",
                error_type=type(exc).__name__,
            )
            return {
                "success": False,
                "error": type(exc).__name__,
            }