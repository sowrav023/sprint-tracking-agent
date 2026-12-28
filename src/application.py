
"""Application orchestration for the Sprint Tracking Agent."""

from typing import Any, Dict, List, Optional

from src.logger import get_logger
from src.alerts.alert_engine import AlertEngine
from src.analysis.blocker_detector import BlockerDetector
from src.analysis.health_calculator import HealthCalculator
from src.data_collection.jira_client import JiraClient
from src.scheduler import Scheduler
from src.services.teams_notification_service import TeamsNotificationService
from src.state_manager import SprintStateManager

logger = get_logger(__name__)


class SprintTrackingApplication:
    """Coordinate sprint analysis, persistence and Teams notifications."""

    def __init__(
        self,
        jira_client: JiraClient,
        state_manager: SprintStateManager,
        health_calculator: HealthCalculator,
        blocker_detector: BlockerDetector,
        alert_engine: AlertEngine,
        teams_notification_service: TeamsNotificationService,
        scheduler: Optional[Scheduler] = None,
    ):
        self.jira_client = jira_client
        self.state_manager = state_manager
        self.health_calculator = health_calculator
        self.blocker_detector = blocker_detector
        self.alert_engine = alert_engine
        self.teams_notification_service = teams_notification_service
        self.scheduler = scheduler

    def _process_sprint(self, sprint) -> Dict[str, Any]:
        """Analyze and process one already-fetched sprint."""

        board_id = str(sprint.board_id)

        health = self.health_calculator.calculate_health(sprint)

        blockers = self.blocker_detector.detect_blockers(sprint)

        alerts = self.alert_engine.generate_alerts(
            sprint=sprint,
            health=health,
            blockers=blockers,
            completion_probability=health.completion_probability,
        )

        # Persist the latest sprint snapshot and health metrics.
        self.state_manager.save_sprint_state(
            sprint=sprint,
            board_id=board_id,
            health=health,
        )

        # Persist generated alerts in the audit trail.
        for alert in alerts:
            self.state_manager.save_alert(alert)

        notification_result = None

        if alerts:
            notification_result = (
                self.teams_notification_service.post_alert_batch(alerts)
            )
        else:
            # Retry previously queued messages when there are no new alerts.
            notification_result = (
                self.teams_notification_service.process_queue()
            )

        logger.info(
            "Sprint processing completed",
            sprint_id=sprint.id,
            board_id=board_id,
            health_score=health.health_score,
            blocker_count=len(blockers),
            alert_count=len(alerts),
        )

        return {
            "success": True,
            "sprint_id": str(sprint.id),
            "board_id": board_id,
            "health": health,
            "blockers": blockers,
            "alerts": alerts,
            "notification_result": notification_result,
        }

    def process_board(self, board_id: str) -> Dict[str, Any]:
        """Fetch and process the active sprint for one board."""

        try:
            sprint = self.jira_client.fetch_active_sprint(
                board_id=board_id,
                include_issues=True,
            )

            if sprint is None:
                return {
                    "success": True,
                    "board_id": str(board_id),
                    "status": "no_active_sprint",
                }

            return self._process_sprint(sprint)

        except Exception as exc:
            logger.error(
                "Board processing failed",
                board_id=board_id,
                error_type=type(exc).__name__,
                error=str(exc),
            )

            return {
                "success": False,
                "board_id": str(board_id),
                "error": str(exc),
            }

    def process_all_boards(
        self,
        board_ids: List[str],
    ) -> Dict[str, Dict[str, Any]]:
        """Fetch and process active sprints across multiple boards."""

        if not board_ids:
            return {}

        try:
            sprint_results = self.jira_client.fetch_all_boards(
                board_ids=board_ids,
                include_issues=True,
            )
        except Exception as exc:
            logger.error(
                "Failed to fetch Jira boards",
                error_type=type(exc).__name__,
                error=str(exc),
            )
            return {
                str(board_id): {
                    "success": False,
                    "error": str(exc),
                }
                for board_id in board_ids
            }

        results = {}

        for board_id in board_ids:
            sprint = sprint_results.get(board_id)

            if sprint is None:
                results[str(board_id)] = {
                    "success": True,
                    "board_id": str(board_id),
                    "status": "no_active_sprint_or_fetch_failed",
                }
                continue

            try:
                results[str(board_id)] = self._process_sprint(sprint)
            except Exception as exc:
                logger.error(
                    "Sprint processing failed",
                    board_id=board_id,
                    error_type=type(exc).__name__,
                    error=str(exc),
                )

                results[str(board_id)] = {
                    "success": False,
                    "board_id": str(board_id),
                    "error": str(exc),
                }

        return results

    def start_polling(
        self,
        board_ids: List[str],
        interval_minutes: int = 15,
        start_immediately: bool = True,
    ) -> None:
        """Schedule recurring processing for configured Jira boards."""

        if self.scheduler is None:
            raise RuntimeError("No scheduler configured")

        if not board_ids:
            raise ValueError("At least one board ID is required")

        self.scheduler.schedule_periodic_task(
            task_id="sprint_tracking_cycle",
            func=lambda: self.process_all_boards(board_ids),
            interval_minutes=interval_minutes,
            start_immediately=start_immediately,
        )

        if not self.scheduler.is_running():
            self.scheduler.start()

    def stop_polling(self) -> None:
        """Stop scheduled sprint processing."""

        if self.scheduler is not None and self.scheduler.is_running():
            self.scheduler.stop()
