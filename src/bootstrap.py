
"""Production bootstrap for the Sprint Tracking Agent."""

from pathlib import Path
from typing import Optional

from src.config import Settings, get_config
from src.application import SprintTrackingApplication
from src.alerts.alert_engine import AlertEngine
from src.analysis.blocker_detector import BlockerDetector
from src.analysis.health_calculator import HealthCalculator
from src.data_collection.jira_client import JiraClient
from src.scheduler import Scheduler
from src.services.teams_notification_service import TeamsNotificationService
from src.state_manager.sprint_state_manager import SprintStateManager
from src.teams_integration.teams_client import TeamsClient
from src.teams_integration.teams_message_queue import TeamsMessageQueue


def create_application(
    config: Optional[Settings] = None,
) -> SprintTrackingApplication:
    """Construct the application using production configuration."""

    config = config or get_config()

    if not config.jira_board_ids:
        raise ValueError("At least one Jira board ID must be configured")

    if not config.teams_enabled:
        raise ValueError(
            "Microsoft Teams is disabled. Set TEAMS_ENABLED=true."
        )

    if not config.teams_webhook_url:
        raise ValueError(
            "Teams is enabled but TEAMS_WEBHOOK_URL is missing."
        )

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

    # Persistent Teams notification queue
    queue_path = Path(config.history_storage_path) / "teams_queue"

    message_queue = TeamsMessageQueue(
        persistence_dir=str(queue_path),
    )

    # Teams notification service
    teams_client = TeamsClient(
        webhook_url=config.teams_webhook_url,
        timeout=config.request_timeout_seconds,
    )

    teams_notification_service = TeamsNotificationService(
        teams_client=teams_client,
        message_queue=message_queue,
        max_retries=config.max_retries,
    )

    # Scheduler
    scheduler = Scheduler()

    return SprintTrackingApplication(
        jira_client=jira_client,
        state_manager=state_manager,
        health_calculator=health_calculator,
        blocker_detector=blocker_detector,
        alert_engine=alert_engine,
        teams_notification_service=teams_notification_service,
        scheduler=scheduler,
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
