"""Report generation for daily standups and retrospectives."""

from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple

from src.analysis import BlockerDetector, HealthCalculator, RetrospectiveAnalyzer
from src.logger import get_logger
from src.models import Alert, DailySummary, Issue, Retrospective, Sprint, SprintHealth

logger = get_logger(__name__)


class ReportGenerator:
    """Generates daily standup and retrospective reports."""

    def __init__(
        self,
        health_calculator: HealthCalculator,
        blocker_detector: BlockerDetector,
        retrospective_analyzer: RetrospectiveAnalyzer,
    ):
        """
        Initialize report generator.

        Args:
            health_calculator: Health calculator instance
            blocker_detector: Blocker detector instance
            retrospective_analyzer: Retrospective analyzer instance
        """
        self.health_calculator = health_calculator
        self.blocker_detector = blocker_detector
        self.retrospective_analyzer = retrospective_analyzer

    def generate_daily_standup(
        self,
        sprint: Sprint,
        health: SprintHealth,
        blockers: List[Dict],
        alerts: List[Alert],
        previous_summary: Optional[DailySummary] = None,
        jira_board_url: Optional[str] = None,
        comment_findings: Optional[List[Dict]] = None,
    ) -> DailySummary:
        """
        Generate daily standup report.

        Args:
            sprint: Sprint to report on
            health: Sprint health metrics
            blockers: List of detected blockers
            alerts: List of generated alerts
            previous_summary: Previous day's summary for comparison
            jira_board_url: URL to Jira sprint board
            comment_findings=comment_findings or [],

        Returns:
            DailySummary object
        """
        try:
            # Get completed issues since previous report
            completed_today = self._get_completed_since_previous(sprint, previous_summary)

            # Get in-progress issues
            in_progress = self._get_in_progress_issues(sprint)

            # Get blocker issues
            blocker_keys = [b.get("issue_key") for b in blockers]

            # Get stale issues
            stale_issues = self._get_stale_issues(sprint)

            # Get overloaded engineers
            overloaded = self._get_overloaded_engineers(sprint)

            # Get top 3 at-risk issues
            at_risk_issues = self._get_at_risk_issues(sprint, health, limit=3)

            # Get recommended focus areas
            recommended_focus = self._get_recommended_focus(sprint, health, blockers)

            # Create summary
            summary = DailySummary(
                sprint_id=sprint.id,
                board_id=sprint.board_id,
                sprint_name=sprint.name,
                generated_at=datetime.utcnow(),
                health_score=health.health_score,
                health_classification=health.classification,
                completion_percentage=health.completion_percentage,
                completed_today=completed_today,
                in_progress=in_progress,
                blockers=blocker_keys,
                stale_issues=stale_issues,
                overloaded_engineers=overloaded,
                top_risks=at_risk_issues,
                at_risk_issues=at_risk_issues,
                recommended_focus=recommended_focus,
                completion_probability=health.completion_probability,
                spillover_risk=health.spillover_risk,
                jira_board_url=jira_board_url,
                metrics={
                    "blocked_issues_count": health.blocked_issues_count,
                    "stagnant_issues_count": health.stagnant_issues_count,
                    "unassigned_issues_count": health.unassigned_issues_count,
                    "team_workload_balance": health.team_workload_balance,
                    "scope_creep_percentage": health.scope_creep_percentage,
                    "velocity_trend": health.velocity_trend,
                    "days_remaining": sprint.days_remaining(),
                    "total_story_points": sprint.total_story_points(),
                    "completed_story_points": sprint.completed_story_points(),
                    "in_progress_story_points": sprint.in_progress_story_points(),
                    "alert_count": len(alerts),
                    "blocker_count": len(blockers),
                },
            )

            logger.info(
                "Generated daily standup report",
                sprint_id=sprint.id,
                completion_percentage=health.completion_percentage,
                health_score=health.health_score,
            )

            return summary

        except Exception as e:
            logger.error("Failed to generate daily standup report", sprint_id=sprint.id, error=str(e))
            raise

    def generate_retrospective(
        self,
        sprint: Sprint,
        health: SprintHealth,
        blockers: List[Dict],
        previous_sprints: Optional[List[Sprint]] = None,
    ) -> Retrospective:
        """
        Generate retrospective report for completed sprint.

        Args:
            sprint: Completed sprint to analyze
            health: Sprint health metrics
            blockers: List of detected blockers
            previous_sprints: Previous 3 sprints for comparison

        Returns:
            Retrospective object
        """
        try:
            # Calculate planned vs delivered
            planned_points = sprint.total_story_points()
            delivered_points = sprint.completed_story_points()
            completion_rate = (delivered_points / planned_points * 100) if planned_points > 0 else 0

            # Get spillover issues
            spillover_issues = self._get_spillover_issues(sprint)
            spillover_points = sum(issue.story_points or 0 for issue in spillover_issues)

            # Get bottleneck issues using retrospective analyzer
            analysis = self.retrospective_analyzer.analyze_sprint_outcome(sprint, previous_sprints)
            bottleneck_data = analysis.get("bottlenecks", [])
            bottleneck_issues = [b.get("issue_key") for b in bottleneck_data[:3]]

            # Get common blockers
            common_blockers = self._get_common_blocker_reasons(blockers)

            # Get action items
            action_items = self._generate_action_items(sprint, health, blockers, bottleneck_issues)

            # Compare to previous sprints
            comparison = self._compare_to_previous_sprints(sprint, previous_sprints)

            # Create retrospective
            retrospective = Retrospective(
                sprint_id=sprint.id,
                board_id=sprint.board_id,
                sprint_name=sprint.name,
                generated_at=datetime.utcnow(),
                planned_story_points=planned_points,
                delivered_story_points=delivered_points,
                completion_rate=completion_rate,
                velocity=delivered_points,
                spillover_issues=[issue.key for issue in spillover_issues],
                spillover_story_points=spillover_points,
                bottleneck_issues=bottleneck_issues,
                common_blockers=common_blockers,
                team_execution_trends={
                    "blocked_issues": health.blocked_issues_count,
                    "stagnant_issues": health.stagnant_issues_count,
                    "unassigned_issues": health.unassigned_issues_count,
                    "workload_balance": health.team_workload_balance,
                },
                action_items=action_items,
                comparison_to_previous=comparison,
            )

            logger.info(
                "Generated retrospective report",
                sprint_id=sprint.id,
                completion_rate=completion_rate,
                spillover_points=spillover_points,
            )

            return retrospective

        except Exception as e:
            logger.error("Failed to generate retrospective report", sprint_id=sprint.id, error=str(e))
            raise

    def _get_completed_since_previous(
        self, sprint: Sprint, previous_summary: Optional[DailySummary]
    ) -> List[str]:
        """Get issues completed since previous report."""
        completed = [issue.key for issue in sprint.issues if issue.is_done()]

        if previous_summary:
            # Filter out issues that were already completed
            previously_completed = set(previous_summary.completed_today)
            completed = [key for key in completed if key not in previously_completed]

        return completed[:10]  # Limit to 10 most recent

    def _get_in_progress_issues(self, sprint: Sprint) -> List[str]:
        """Get in-progress issues."""
        in_progress = [issue.key for issue in sprint.issues if issue.is_in_progress()]
        return in_progress[:10]  # Limit to 10

    def _get_stale_issues(self, sprint: Sprint) -> List[str]:
        """Get stale issues (unchanged for 2+ days)."""
        stale = [issue.key for issue in sprint.issues if issue.is_stagnant(48) and not issue.is_done()]
        return stale[:5]  # Limit to 5

    def _get_overloaded_engineers(self, sprint: Sprint) -> List[str]:
        """Get overloaded team members (>13 story points)."""
        assignee_points = {}

        for issue in sprint.issues:
            if issue.assignee and not issue.is_done():
                assignee_points[issue.assignee] = assignee_points.get(issue.assignee, 0) + (
                    issue.story_points or 0
                )

        overloaded = [name for name, points in assignee_points.items() if points > 13]
        return overloaded

    def _get_at_risk_issues(self, sprint: Sprint, health: SprintHealth, limit: int = 3) -> List[str]:
        """Get at-risk issues."""
        at_risk = []

        for issue in sprint.issues:
            if issue.is_done():
                continue

            # Issue is at-risk if:
            # 1. It's blocked
            # 2. It's stagnant
            # 3. It has high story points and low progress
            # 4. It's unassigned

            is_at_risk = (
                issue.is_blocked()
                or issue.is_stagnant(48)
                or (issue.story_points and issue.story_points >= 5 and issue.assignee is None)
                or (issue.story_points and issue.story_points >= 8 and issue.is_in_progress())
            )

            if is_at_risk:
                at_risk.append(issue.key)

        return at_risk[:limit]

    def _get_recommended_focus(
        self, sprint: Sprint, health: SprintHealth, blockers: List[Dict]
    ) -> List[str]:
        """Get recommended focus areas for the team."""
        recommendations = []

        # If health is critical, focus on blockers
        if health.health_score < 50:
            recommendations.append("🔴 CRITICAL: Resolve blockers immediately")

        # If completion probability is low, focus on high-point issues
        if health.completion_probability < 60:
            recommendations.append("⚠️ Focus on completing high-point issues")

        # If there are stagnant issues, focus on unblocking them
        if health.stagnant_issues_count > 0:
            recommendations.append("🔄 Unblock stagnant issues")

        # If there are unassigned issues, focus on assignment
        if health.unassigned_issues_count > 0:
            recommendations.append("👤 Assign unassigned issues")

        # If scope creep is high, focus on scope management
        if health.scope_creep_percentage > 20:
            recommendations.append("📋 Manage scope creep")

        # If workload is imbalanced, focus on load balancing
        if health.team_workload_balance < 0.7:
            recommendations.append("⚖️ Balance team workload")

        return recommendations[:5]  # Limit to 5 recommendations

    def _get_spillover_issues(self, sprint: Sprint) -> List[Issue]:
        """Get issues that will spill over (not completed by sprint end)."""
        spillover = [issue for issue in sprint.issues if not issue.is_done()]
        return spillover

    def _get_common_blocker_reasons(self, blockers: List[Dict]) -> List[str]:
        """Get common blocker reasons."""
        reasons = {}

        for blocker in blockers:
            reason = blocker.get("reason", "Unknown")
            reasons[reason] = reasons.get(reason, 0) + 1

        # Sort by frequency and return top 3
        sorted_reasons = sorted(reasons.items(), key=lambda x: x[1], reverse=True)
        return [reason for reason, count in sorted_reasons[:3]]

    def _generate_action_items(
        self,
        sprint: Sprint,
        health: SprintHealth,
        blockers: List[Dict],
        bottleneck_issues: List[str],
    ) -> List[str]:
        """Generate action items for next sprint."""
        actions = []

        # If completion rate is low, action item to improve estimation
        if health.completion_percentage < 70:
            actions.append("Improve story point estimation accuracy")

        # If there are many blockers, action item to prevent blockers
        if len(blockers) > 3:
            actions.append("Implement blocker prevention process")

        # If there are bottleneck issues, action item to address them
        if bottleneck_issues:
            actions.append(f"Address bottleneck issues: {', '.join(bottleneck_issues[:2])}")

        # If workload is imbalanced, action item to balance
        if health.team_workload_balance < 0.7:
            actions.append("Improve team workload distribution")

        # If scope creep is high, action item to manage scope
        if health.scope_creep_percentage > 20:
            actions.append("Implement scope management process")

        return actions[:5]  # Limit to 5 action items

    def _compare_to_previous_sprints(
        self, sprint: Sprint, previous_sprints: Optional[List[Sprint]]
    ) -> Dict:
        """Compare metrics to previous sprints."""
        if not previous_sprints or len(previous_sprints) == 0:
            return {}

        current_velocity = sprint.completed_story_points()
        previous_velocities = [s.completed_story_points() for s in previous_sprints]
        avg_previous_velocity = sum(previous_velocities) / len(previous_velocities)

        velocity_trend = (
            ((current_velocity - avg_previous_velocity) / avg_previous_velocity * 100)
            if avg_previous_velocity > 0
            else 0
        )

        return {
            "current_velocity": current_velocity,
            "average_previous_velocity": avg_previous_velocity,
            "velocity_trend_percentage": velocity_trend,
            "previous_sprint_count": len(previous_sprints),
        }

    def get_report_summary(self, summary: DailySummary) -> Dict:
        """
        Get a summary of the daily report.

        Args:
            summary: Daily summary

        Returns:
            Dictionary with summary statistics
        """
        return {
            "sprint_id": summary.sprint_id,
            "sprint_name": summary.sprint_name,
            "health_score": summary.health_score,
            "health_classification": summary.health_classification,
            "completion_percentage": summary.completion_percentage,
            "completion_probability": summary.completion_probability,
            "spillover_risk": summary.spillover_risk,
            "completed_today": len(summary.completed_today),
            "in_progress": len(summary.in_progress),
            "blockers": len(summary.blockers),
            "stale_issues": len(summary.stale_issues),
            "at_risk_issues": len(summary.at_risk_issues),
            "overloaded_engineers": len(summary.overloaded_engineers),
            "comment_findings": len(summary.comment_findings),
        }

    def get_retrospective_summary(self, retrospective: Retrospective) -> Dict:
        """
        Get a summary of the retrospective report.

        Args:
            retrospective: Retrospective report

        Returns:
            Dictionary with summary statistics
        """
        return {
            "sprint_id": retrospective.sprint_id,
            "sprint_name": retrospective.sprint_name,
            "planned_story_points": retrospective.planned_story_points,
            "delivered_story_points": retrospective.delivered_story_points,
            "completion_rate": retrospective.completion_rate,
            "velocity": retrospective.velocity,
            "spillover_story_points": retrospective.spillover_story_points,
            "spillover_issues_count": len(retrospective.spillover_issues),
            "bottleneck_issues_count": len(retrospective.bottleneck_issues),
            "action_items_count": len(retrospective.action_items),
        }
