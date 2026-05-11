"""Alert generation and deduplication engine."""

import uuid
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple

from src.logger import get_logger
from src.models import Alert, AlertSeverity, AlertType, Sprint, SprintHealth
from src.state_manager import SprintStateManager

logger = get_logger(__name__)


class AlertEngine:
    """Generates, deduplicates, and manages sprint alerts."""

    # Alert thresholds
    BLOCKED_ISSUE_THRESHOLD_HOURS = 24
    COMPLETION_PROBABILITY_MEDIUM_THRESHOLD = 60
    COMPLETION_PROBABILITY_HIGH_THRESHOLD = 40
    HEALTH_CRITICAL_THRESHOLD = 50
    SCOPE_CREEP_THRESHOLD = 20
    STAGNANT_ISSUE_THRESHOLD_HOURS = 48

    # Deduplication window (hours)
    DEDUP_WINDOW_HOURS = 4

    # Alert batching window (minutes)
    BATCH_WINDOW_MINUTES = 5

    def __init__(self, state_manager: SprintStateManager):
        """
        Initialize alert engine.

        Args:
            state_manager: Sprint state manager for persistence
        """
        self.state_manager = state_manager
        self.alert_history: Dict[str, List[Alert]] = {}

    def generate_alerts(
        self,
        sprint: Sprint,
        health: SprintHealth,
        blockers: List[Dict],
        completion_probability: float,
    ) -> List[Alert]:
        """
        Generate alerts based on sprint conditions.

        Args:
            sprint: Sprint to analyze
            health: Sprint health metrics
            blockers: List of detected blockers
            completion_probability: Predicted completion probability

        Returns:
            List of generated alerts
        """
        alerts = []

        try:
            # Generate blocker alerts
            blocker_alerts = self._generate_blocker_alerts(sprint, blockers)
            alerts.extend(blocker_alerts)

            # Generate health degradation alerts
            health_alerts = self._generate_health_alerts(sprint, health)
            alerts.extend(health_alerts)

            # Generate completion probability alerts
            probability_alerts = self._generate_completion_probability_alerts(
                sprint, completion_probability
            )
            alerts.extend(probability_alerts)

            # Generate scope creep alerts
            scope_alerts = self._generate_scope_creep_alerts(sprint, health)
            alerts.extend(scope_alerts)

            # Generate unassigned critical issue alerts
            unassigned_alerts = self._generate_unassigned_alerts(sprint)
            alerts.extend(unassigned_alerts)

            # Deduplicate alerts
            deduplicated_alerts = self._deduplicate_alerts(sprint.id, alerts)

            logger.info(
                "Generated alerts",
                sprint_id=sprint.id,
                alert_count=len(deduplicated_alerts),
            )

            return deduplicated_alerts

        except Exception as e:
            logger.error("Failed to generate alerts", sprint_id=sprint.id, error=str(e))
            raise

    def _generate_blocker_alerts(self, sprint: Sprint, blockers: List[Dict]) -> List[Alert]:
        """Generate alerts for blocked issues."""
        alerts = []

        for blocker in blockers:
            issue_key = blocker.get("issue_key")
            reason = blocker.get("reason", "Unknown")
            severity = blocker.get("severity", "High")
            age_hours = blocker.get("age_hours", 0)
            assignee = blocker.get("assignee")
            story_points = blocker.get("story_points", 0)

            # Map blocker severity to alert severity
            alert_severity = self._map_blocker_severity_to_alert(severity)

            # Get affected issues
            affected_issues = blocker.get("affected_issues", [])

            alert = Alert(
                alert_id=str(uuid.uuid4()),
                sprint_id=sprint.id,
                board_id=sprint.board_id,
                alert_type=AlertType.BLOCKED_ISSUE,
                severity=alert_severity,
                timestamp=datetime.utcnow(),
                issue_key=issue_key,
                message=f"Issue {issue_key} is blocked: {reason} (blocked for {age_hours}h)",
                recommended_action=f"Investigate and resolve blocker for {issue_key}. "
                f"This is blocking {len(affected_issues)} dependent issue(s).",
                owner=assignee,
                affected_issues=affected_issues,
                context={
                    "blocker_reason": reason,
                    "blocked_duration_hours": age_hours,
                    "story_points": story_points,
                    "affected_count": len(affected_issues),
                },
            )

            alerts.append(alert)

        return alerts

    def _generate_health_alerts(self, sprint: Sprint, health: SprintHealth) -> List[Alert]:
        """Generate alerts for health degradation."""
        alerts = []

        # Check if health is critical
        if health.health_score < self.HEALTH_CRITICAL_THRESHOLD:
            alert = Alert(
                alert_id=str(uuid.uuid4()),
                sprint_id=sprint.id,
                board_id=sprint.board_id,
                alert_type=AlertType.HEALTH_DEGRADATION,
                severity=AlertSeverity.HIGH,
                timestamp=datetime.utcnow(),
                message=f"Sprint health is critical: {health.classification} "
                f"(score: {health.health_score}/100)",
                recommended_action="Review sprint scope and blockers. Consider scope reduction "
                "or extending sprint timeline.",
                affected_issues=[],
                context={
                    "health_score": health.health_score,
                    "classification": health.classification,
                    "completion_percentage": health.completion_percentage,
                    "blocked_issues": health.blocked_issues_count,
                    "stagnant_issues": health.stagnant_issues_count,
                },
            )

            alerts.append(alert)

        return alerts

    def _generate_completion_probability_alerts(
        self, sprint: Sprint, completion_probability: float
    ) -> List[Alert]:
        """Generate alerts for low completion probability."""
        alerts = []

        # High severity alert if probability is very low
        if completion_probability < self.COMPLETION_PROBABILITY_HIGH_THRESHOLD:
            alert = Alert(
                alert_id=str(uuid.uuid4()),
                sprint_id=sprint.id,
                board_id=sprint.board_id,
                alert_type=AlertType.COMPLETION_PROBABILITY_LOW,
                severity=AlertSeverity.HIGH,
                timestamp=datetime.utcnow(),
                message=f"Sprint completion probability is very low: {completion_probability:.0f}%",
                recommended_action="Immediately review sprint scope. Consider reducing scope "
                "or extending timeline to improve completion probability.",
                affected_issues=[],
                context={
                    "completion_probability": completion_probability,
                    "threshold": self.COMPLETION_PROBABILITY_HIGH_THRESHOLD,
                },
            )

            alerts.append(alert)

        # Medium severity alert if probability is moderate
        elif completion_probability < self.COMPLETION_PROBABILITY_MEDIUM_THRESHOLD:
            alert = Alert(
                alert_id=str(uuid.uuid4()),
                sprint_id=sprint.id,
                board_id=sprint.board_id,
                alert_type=AlertType.COMPLETION_PROBABILITY_LOW,
                severity=AlertSeverity.MEDIUM,
                timestamp=datetime.utcnow(),
                message=f"Sprint completion probability is moderate: {completion_probability:.0f}%",
                recommended_action="Monitor sprint progress closely. Be prepared to adjust scope "
                "if completion probability continues to decline.",
                affected_issues=[],
                context={
                    "completion_probability": completion_probability,
                    "threshold": self.COMPLETION_PROBABILITY_MEDIUM_THRESHOLD,
                },
            )

            alerts.append(alert)

        return alerts

    def _generate_scope_creep_alerts(self, sprint: Sprint, health: SprintHealth) -> List[Alert]:
        """Generate alerts for scope creep."""
        alerts = []

        if health.scope_creep_percentage > self.SCOPE_CREEP_THRESHOLD:
            alert = Alert(
                alert_id=str(uuid.uuid4()),
                sprint_id=sprint.id,
                board_id=sprint.board_id,
                alert_type=AlertType.SCOPE_CREEP,
                severity=AlertSeverity.MEDIUM,
                timestamp=datetime.utcnow(),
                message=f"Scope creep detected: {health.scope_creep_percentage:.1f}% "
                f"({health.unassigned_issues_count} unassigned issues)",
                recommended_action="Review unassigned issues and either assign them or move them "
                "to the backlog to prevent scope creep.",
                affected_issues=[],
                context={
                    "scope_creep_percentage": health.scope_creep_percentage,
                    "unassigned_count": health.unassigned_issues_count,
                    "threshold": self.SCOPE_CREEP_THRESHOLD,
                },
            )

            alerts.append(alert)

        return alerts

    def _generate_unassigned_alerts(self, sprint: Sprint) -> List[Alert]:
        """Generate alerts for unassigned critical issues."""
        alerts = []

        # Find unassigned issues with high story points
        unassigned_critical = [
            issue
            for issue in sprint.issues
            if issue.assignee is None and (issue.story_points or 0) >= 5 and not issue.is_done()
        ]

        for issue in unassigned_critical:
            alert = Alert(
                alert_id=str(uuid.uuid4()),
                sprint_id=sprint.id,
                board_id=sprint.board_id,
                alert_type=AlertType.UNASSIGNED_CRITICAL,
                severity=AlertSeverity.CRITICAL,
                timestamp=datetime.utcnow(),
                issue_key=issue.key,
                message=f"Critical unassigned issue: {issue.key} ({issue.story_points} points)",
                recommended_action=f"Immediately assign {issue.key} to a team member.",
                affected_issues=[issue.key],
                context={
                    "story_points": issue.story_points,
                    "issue_summary": issue.summary,
                },
            )

            alerts.append(alert)

        return alerts

    def _deduplicate_alerts(self, sprint_id: str, new_alerts: List[Alert]) -> List[Alert]:
        """
        Deduplicate alerts based on type and issue.

        Prevents duplicate alerts from same condition within dedup window.

        Args:
            sprint_id: Sprint ID
            new_alerts: New alerts to check

        Returns:
            Deduplicated alerts
        """
        deduplicated = []
        dedup_cutoff = datetime.utcnow() - timedelta(hours=self.DEDUP_WINDOW_HOURS)

        # Load existing alerts from state
        existing_alerts = self.state_manager.get_recent_alerts(sprint_id, self.DEDUP_WINDOW_HOURS)

        for new_alert in new_alerts:
            # Check if similar alert exists
            is_duplicate = False

            for existing_alert in existing_alerts:
                if self._is_duplicate_alert(new_alert, existing_alert):
                    is_duplicate = True
                    logger.info(
                        "Deduplicating alert",
                        sprint_id=sprint_id,
                        alert_type=new_alert.alert_type,
                        issue_key=new_alert.issue_key,
                    )
                    break

            if not is_duplicate:
                deduplicated.append(new_alert)

        return deduplicated

    def _is_duplicate_alert(self, alert1: Alert, alert2: Alert) -> bool:
        """
        Check if two alerts are duplicates.

        Alerts are duplicates if they have the same type and issue key.

        Args:
            alert1: First alert
            alert2: Second alert

        Returns:
            True if alerts are duplicates
        """
        return (
            alert1.alert_type == alert2.alert_type
            and alert1.issue_key == alert2.issue_key
            and alert1.sprint_id == alert2.sprint_id
        )

    def generate_resolution_notification(
        self, sprint_id: str, board_id: str, issue_key: str, alert_type: AlertType
    ) -> Optional[Alert]:
        """
        Generate a resolution notification for a resolved alert.

        Args:
            sprint_id: Sprint ID
            board_id: Board ID
            issue_key: Issue key that was resolved
            alert_type: Type of alert that was resolved

        Returns:
            Resolution notification alert or None
        """
        try:
            # Determine resolution type based on alert type
            if alert_type == AlertType.BLOCKED_ISSUE:
                resolution_type = AlertType.BLOCKER_RESOLVED
                message = f"Blocker resolved: {issue_key} is no longer blocked"
            elif alert_type == AlertType.HEALTH_DEGRADATION:
                resolution_type = AlertType.HEALTH_IMPROVED
                message = "Sprint health has improved"
            else:
                return None

            alert = Alert(
                alert_id=str(uuid.uuid4()),
                sprint_id=sprint_id,
                board_id=board_id,
                alert_type=resolution_type,
                severity=AlertSeverity.LOW,
                timestamp=datetime.utcnow(),
                issue_key=issue_key,
                message=message,
                recommended_action="Continue monitoring sprint progress.",
                affected_issues=[],
                resolved=True,
                resolved_at=datetime.utcnow(),
            )

            logger.info(
                "Generated resolution notification",
                sprint_id=sprint_id,
                issue_key=issue_key,
                alert_type=alert_type,
            )

            return alert

        except Exception as e:
            logger.error(
                "Failed to generate resolution notification",
                sprint_id=sprint_id,
                issue_key=issue_key,
                error=str(e),
            )
            return None

    def batch_alerts(self, alerts: List[Alert], window_minutes: int = 5) -> List[List[Alert]]:
        """
        Batch alerts for delivery.

        Groups alerts that occur within the specified time window.

        Args:
            alerts: Alerts to batch
            window_minutes: Time window in minutes

        Returns:
            List of alert batches
        """
        if not alerts:
            return []

        # Sort alerts by timestamp
        sorted_alerts = sorted(alerts, key=lambda a: a.timestamp)

        batches = []
        current_batch = [sorted_alerts[0]]
        batch_start = sorted_alerts[0].timestamp

        for alert in sorted_alerts[1:]:
            time_diff = (alert.timestamp - batch_start).total_seconds() / 60

            if time_diff <= window_minutes:
                current_batch.append(alert)
            else:
                batches.append(current_batch)
                current_batch = [alert]
                batch_start = alert.timestamp

        # Add final batch
        if current_batch:
            batches.append(current_batch)

        return batches

    def _map_blocker_severity_to_alert(self, blocker_severity: str) -> AlertSeverity:
        """
        Map blocker severity to alert severity.

        Args:
            blocker_severity: Blocker severity level

        Returns:
            Alert severity level
        """
        severity_map = {
            "Critical": AlertSeverity.CRITICAL,
            "High": AlertSeverity.HIGH,
            "Medium": AlertSeverity.MEDIUM,
        }

        return severity_map.get(blocker_severity, AlertSeverity.MEDIUM)

    def get_alert_summary(self, alerts: List[Alert]) -> Dict:
        """
        Get summary statistics for alerts.

        Args:
            alerts: List of alerts

        Returns:
            Dictionary with summary statistics
        """
        if not alerts:
            return {
                "total_alerts": 0,
                "critical_count": 0,
                "high_count": 0,
                "medium_count": 0,
                "low_count": 0,
                "by_type": {},
            }

        severity_counts = {
            AlertSeverity.CRITICAL: 0,
            AlertSeverity.HIGH: 0,
            AlertSeverity.MEDIUM: 0,
            AlertSeverity.LOW: 0,
        }

        type_counts = {}

        for alert in alerts:
            severity_counts[alert.severity] = severity_counts.get(alert.severity, 0) + 1
            type_counts[alert.alert_type] = type_counts.get(alert.alert_type, 0) + 1

        return {
            "total_alerts": len(alerts),
            "critical_count": severity_counts[AlertSeverity.CRITICAL],
            "high_count": severity_counts[AlertSeverity.HIGH],
            "medium_count": severity_counts[AlertSeverity.MEDIUM],
            "low_count": severity_counts[AlertSeverity.LOW],
            "by_type": {str(k): v for k, v in type_counts.items()},
        }
