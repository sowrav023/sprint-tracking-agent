
"""Production bootstrap for the Sprint Tracking Agent."""

from typing import Optional

from src.config import Settings, get_config
from src.application import SprintTrackingApplication
from src.alerts.alert_engine import AlertEngine
from src.analysis.blocker_detector import BlockerDetector
from src.analysis.comment_analyzer import CommentAnalyzer
from src.analysis.health_calculator import HealthCalculator
from src.analysis.retrospective_analyzer import RetrospectiveAnalyzer
from src.data_collection.jira_client import JiraClient
from src.reporting.report_generator import ReportGenerator
from src.scheduler import Scheduler
from src.services.email_notification_service import EmailNotificationService
from src.state_manager.sprint_state_manager import SprintStateManager


def create_application(
    config: Optional[Settings] = None,
) -> SprintTrackingApplication:
    """Construct the application using production configuration."""

    config = config or get_config()

    if not config.jira_board_ids:
        raise ValueError("At least one Jira board ID must be configured")

    # Jira connection
    jira_client = JiraClient(
        url=config.jira_url,
        email=config.jira_email,
        token=config.jira_token,
        timeout=config.request_timeout_seconds,
        max_retries=config.max_retries,
    )

    # Persistent sprint and alert storage
    state_manager = SprintStateManager(
        state_storage_path=config.state_storage_path,
    )

    # Sprint analysis
    health_calculator = HealthCalculator()
    blocker_detector = BlockerDetector()
    alert_engine = AlertEngine(state_manager)
    comment_analyzer = CommentAnalyzer()

    # Sprint reporting
    retrospective_analyzer = RetrospectiveAnalyzer()
    report_generator = ReportGenerator(
        health_calculator=health_calculator,
        blocker_detector=blocker_detector,
        retrospective_analyzer=retrospective_analyzer,
    )

    # Gmail notifications are optional.
    email_notification_service = None

    if getattr(config, "gmail_enabled", False):
        gmail_address = getattr(config, "gmail_address", None)
        gmail_app_password = getattr(config, "gmail_app_password", None)
        email_recipients = getattr(config, "email_recipients", [])

        if not gmail_address or not gmail_app_password:
            raise ValueError(
                "Gmail is enabled but GMAIL_ADDRESS or "
                "GMAIL_APP_PASSWORD is missing."
            )

        if not email_recipients:
            raise ValueError(
                "Gmail is enabled but EMAIL_RECIPIENTS is empty."
            )

        email_notification_service = EmailNotificationService(
            gmail_address=gmail_address,
            app_password=gmail_app_password,
            recipients=email_recipients,
            smtp_host=getattr(config, "smtp_host", "smtp.gmail.com"),
            smtp_port=getattr(config, "smtp_port", 587),
        )

    # Scheduler
    scheduler = Scheduler()

    return SprintTrackingApplication(
        jira_client=jira_client,
        state_manager=state_manager,
        health_calculator=health_calculator,
        blocker_detector=blocker_detector,
        alert_engine=alert_engine,
        email_notification_service=email_notification_service,
        comment_analyzer=comment_analyzer,
        report_generator=report_generator,
        scheduler=scheduler,
        standup_time=config.standup_time,
        standup_timezone=config.standup_timezone,
    )

def start_application(
    config: Optional[Settings] = None,
    start_immediately: bool = True,
) -> SprintTrackingApplication:
    """Build and start scheduled sprint monitoring."""

    config = config or get_config()
    application = create_application(config)

    interval_minutes = config.fetch_interval_hours * 60

    if interval_minutes <= 0:
        raise ValueError("FETCH_INTERVAL_HOURS must be positive")

    application.start_polling(
        board_ids=config.get_board_ids(),
        interval_minutes=interval_minutes,
        start_immediately=start_immediately,
    )

    return application
