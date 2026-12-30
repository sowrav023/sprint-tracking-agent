
"""Application orchestration for the Sprint Tracking Agent."""

from typing import Any, Dict, List, Optional

from src.logger import get_logger
from src.alerts.alert_engine import AlertEngine
from src.analysis.blocker_detector import BlockerDetector
from src.analysis.health_calculator import HealthCalculator
from src.data_collection.jira_client import JiraClient
from src.scheduler import Scheduler
from src.services.teams_notification_service import TeamsNotificationService
from src.services.email_notification_service import EmailNotificationService
from src.state_manager import SprintStateManager
from src.analysis.comment_analyzer import CommentAnalyzer
from src.reporting.report_generator import ReportGenerator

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
        teams_notification_service: Optional[TeamsNotificationService] = None,
        email_notification_service: Optional[EmailNotificationService] = None,
        comment_analyzer: Optional[CommentAnalyzer] = None,
        report_generator: Optional[ReportGenerator] = None,
        scheduler: Optional[Scheduler] = None,
        standup_time: str = "09:00",
        standup_timezone: str = "Asia/Kolkata",
    ):
        self.jira_client = jira_client
        self.state_manager = state_manager
        self.health_calculator = health_calculator
        self.blocker_detector = blocker_detector
        self.alert_engine = alert_engine
        self.teams_notification_service = teams_notification_service
        self.email_notification_service = email_notification_service
        self.comment_analyzer = comment_analyzer or CommentAnalyzer()
        self.report_generator = report_generator
        self.scheduler = scheduler
        self.standup_time = standup_time
        self.standup_timezone = standup_timezone
        self.latest_summaries = {}

    def _analyze_sprint_comments(self, sprint) -> Dict[str, Any]:
        """Fetch and analyze comments for every issue in a sprint."""

        findings = []
        retrieval_errors = []

        for issue in getattr(sprint, "issues", []):
            issue_key = getattr(issue, "key", None)

            if not issue_key:
                continue

            try:
                comments = self.jira_client.fetch_issue_comments(issue_key)

                issue_findings = self.comment_analyzer.analyze_comments(
                    issue_key=issue_key,
                    comments=comments,
                )

                findings.extend(issue_findings)

            except Exception as exc:
                retrieval_errors.append({
                    "issue_key": issue_key,
                    "error": type(exc).__name__,
                })

                logger.warning(
                    "Failed to analyze Jira issue comments",
                    issue_key=issue_key,
                    error_type=type(exc).__name__,
                )

        return {
            "findings": findings,
            "retrieval_errors": retrieval_errors,
        }

    def _format_sprint_email(self, summary):
        """Format a DailySummary into an email subject and text body."""

        subject = f"Sprint Report: {summary.sprint_name}"

        lines = [
            f"Sprint: {summary.sprint_name}",
            f"Sprint ID: {summary.sprint_id}",
            f"Board ID: {summary.board_id}",
            f"Generated: {summary.generated_at}",
            "",
            "SPRINT HEALTH",
            f"Health Score: {summary.health_score}/100",
            f"Health Classification: {summary.health_classification}",
            f"Completion: {summary.completion_percentage:.1f}%",
            f"Completion Probability: {summary.completion_probability:.1f}%",
            f"Spillover Risk: {summary.spillover_risk}",
            "",
        ]

        sections = [
            ("Completed Today", summary.completed_today),
            ("In Progress", summary.in_progress),
            ("Blockers", summary.blockers),
            ("Stale Issues", summary.stale_issues),
            ("Top Risks", summary.top_risks),
            ("At-Risk Issues", summary.at_risk_issues),
            ("Recommended Focus", summary.recommended_focus),
            ("Overloaded Engineers", summary.overloaded_engineers),
        ]

        for heading, items in sections:
            lines.append(heading)
            if items:
                lines.extend(f"- {item}" for item in items)
            else:
                lines.append("- None reported")
            lines.append("")

        lines.append("JIRA COMMENT ANALYSIS")

        if summary.comment_findings:
            for finding in summary.comment_findings:
                lines.append(
                    f"- [{finding.get('category', 'finding').upper()}] "
                    f"{finding.get('issue_key', 'Unknown issue')}: "
                    f"{finding.get('comment', '')}"
                )
                if finding.get("author"):
                    lines.append(f"  Author: {finding['author']}")
        else:
            lines.append("- No findings detected")

        lines.extend(["", "ADDITIONAL METRICS"])

        if summary.metrics:
            for key, value in summary.metrics.items():
                lines.append(f"- {key}: {value}")
        else:
            lines.append("- No additional metrics")

        if summary.jira_board_url:
            lines.extend(["", f"Jira Board: {summary.jira_board_url}"])

        lines.extend([
            "",
            "Note: Comment analysis findings are automated signals "
            "and should be reviewed by the team.",
        ])

        return subject, "\n".join(lines)

    def send_daily_email_reports(self) -> Dict[str, Any]:
        """Send the latest cached sprint summary for each board."""

        if self.email_notification_service is None:
            logger.info("Daily email skipped: Gmail is not configured")
            return {}

        if not self.latest_summaries:
            logger.info("Daily email skipped: no sprint summaries available")
            return {}

        results = {}

        for board_id, summary in self.latest_summaries.items():
            try:
                subject, body = self._format_sprint_email(summary)
                results[board_id] = self.email_notification_service.send_email(
                    subject=subject,
                    text_body=body,
                )
            except Exception as exc:
                results[board_id] = {
                    "success": False,
                    "error": type(exc).__name__,
                }
                logger.error(
                    "Daily sprint email failed",
                    board_id=board_id,
                    error_type=type(exc).__name__,
                )

        return results

    def _process_sprint(self, sprint) -> Dict[str, Any]:
        """Analyze, report, notify and persist one sprint."""

        board_id = str(sprint.board_id)

        # Retrieve and analyze Jira comments.
        comment_analysis = self._analyze_sprint_comments(sprint)
        comment_findings = comment_analysis["findings"]
        comment_errors = comment_analysis["retrieval_errors"]

        # Calculate sprint health and blockers.
        health = self.health_calculator.calculate_health(sprint)
        blockers = self.blocker_detector.detect_blockers(sprint)

        alerts = self.alert_engine.generate_alerts(
            sprint=sprint,
            health=health,
            blockers=blockers,
            completion_probability=health.completion_probability,
        )

        # Generate the daily sprint report.
        summary = None

        if self.report_generator is not None:
            summary = self.report_generator.generate_daily_standup(
                sprint=sprint,
                health=health,
                blockers=blockers,
                alerts=alerts,
                comment_findings=comment_findings,
            )

        # Cache the latest report. Email delivery is handled by the
        # separate daily scheduled task, not by hourly sprint processing.
        email_result = None

        if summary is not None:
            self.latest_summaries[board_id] = summary

        # Persist sprint state and alerts.
        self.state_manager.save_sprint_state(
            sprint=sprint,
            board_id=board_id,
            health=health,
        )

        for alert in alerts:
            self.state_manager.save_alert(alert)

        # Teams remains optional while its integration is paused.
        notification_result = None

        if self.teams_notification_service is not None:
            if alerts:
                notification_result = (
                    self.teams_notification_service.post_alert_batch(alerts)
                )
            else:
                notification_result = (
                    self.teams_notification_service.process_queue()
                )

        logger.info(
            "Sprint processing completed",
            sprint_id=str(sprint.id),
            board_id=board_id,
            health_score=health.health_score,
            blocker_count=len(blockers),
            alert_count=len(alerts),
            comment_finding_count=len(comment_findings),
            email_sent=bool(
                email_result and email_result.get("success")
            ),
        )

        return {
            "success": True,
            "sprint_id": str(sprint.id),
            "board_id": board_id,
            "health": health,
            "blockers": blockers,
            "alerts": alerts,
            "notification_result": notification_result,
            "email_result": email_result,
            "comment_findings": comment_findings,
            "comment_retrieval_errors": comment_errors,
            "summary": summary,
        }

    def process_board(self, board_id: str) -> Dict[str, Any]:
        """Fetch and process the active sprint for one board."""

        try:
            sprint = self.jira_client.fetch_active_sprint(
                board_id=board_id,
                include_issues=True,
            )

            if sprint is None:
                self.latest_summaries.pop(str(board_id), None)
                return {
                    "success": True,
                    "board_id": str(board_id),
                    "status": "no_active_sprint",
                }

            return self._process_sprint(sprint)

        except Exception as exc:
            self.latest_summaries.pop(str(board_id), None)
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
            for board_id in board_ids:
             self.latest_summaries.pop(str(board_id), None)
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
                self.latest_summaries.pop(str(board_id), None)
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
         """Schedule recurring sprint processing and daily email reports."""

         if self.scheduler is None:
            raise RuntimeError("No scheduler configured")

         if not board_ids:
            raise ValueError("At least one board ID is required")

         if self.email_notification_service is not None:
            try:
                if (
                    not isinstance(self.standup_time, str)
                    or len(self.standup_time) != 5
                    or self.standup_time[2] != ":"
                    or not self.standup_time[:2].isdigit()
                    or not self.standup_time[3:].isdigit()
                ):
                    raise ValueError

                hour = int(self.standup_time[:2])
                minute = int(self.standup_time[3:])

                if not (0 <= hour <= 23 and 0 <= minute <= 59):
                    raise ValueError

            except (ValueError, AttributeError):
                raise ValueError(
                    "standup_time must use valid HH:MM format"
                )

         self.scheduler.schedule_periodic_task(
            task_id="sprint_tracking_cycle",
            func=lambda: self.process_all_boards(board_ids),
            interval_minutes=interval_minutes,
            start_immediately=start_immediately,
        )

         if self.email_notification_service is not None:
            self.scheduler.schedule_daily_task(
                task_id="daily_sprint_email",
                func=self.send_daily_email_reports,
                hour=hour,
                minute=minute,
                timezone=self.standup_timezone,
            )

         if not self.scheduler.is_running():
            self.scheduler.start()

    def stop_polling(self) -> None:
        """Stop scheduled sprint processing."""

        if self.scheduler is not None and self.scheduler.is_running():
            self.scheduler.stop()
