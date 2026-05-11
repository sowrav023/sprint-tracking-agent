"""Sprint retrospective analysis."""

from datetime import datetime, timedelta
from typing import Dict, List, Optional

from src.logger import get_logger
from src.models import Issue, IssueStatus, Sprint

logger = get_logger(__name__)


class RetrospectiveAnalyzer:
    """Analyzes sprint outcomes and generates retrospective insights."""

    def __init__(self):
        """Initialize retrospective analyzer."""
        pass

    def analyze_sprint_outcome(
        self,
        sprint: Sprint,
        historical_sprints: Optional[List[Sprint]] = None,
    ) -> Dict:
        """
        Analyze sprint outcome and generate retrospective.

        Args:
            sprint: Completed sprint to analyze
            historical_sprints: Previous sprints for comparison

        Returns:
            Dictionary with retrospective analysis
        """
        try:
            # Calculate metrics
            planned_points = sprint.total_story_points()
            delivered_points = sprint.completed_story_points()
            spillover_points = planned_points - delivered_points

            # Calculate rates
            delivery_rate = (delivered_points / planned_points * 100) if planned_points > 0 else 0
            spillover_rate = (spillover_points / planned_points * 100) if planned_points > 0 else 0

            # Analyze bottlenecks
            bottlenecks = self._analyze_bottlenecks(sprint)

            # Compare to historical data
            historical_comparison = self._compare_to_historical(sprint, historical_sprints or [])

            # Identify action items
            action_items = self._generate_action_items(sprint, bottlenecks)

            logger.info(
                "Analyzed sprint outcome",
                sprint_id=sprint.id,
                planned_points=planned_points,
                delivered_points=delivered_points,
                delivery_rate=delivery_rate,
            )

            return {
                "sprint_id": sprint.id,
                "sprint_name": sprint.name,
                "planned_story_points": planned_points,
                "delivered_story_points": delivered_points,
                "spillover_story_points": spillover_points,
                "delivery_rate": delivery_rate,
                "spillover_rate": spillover_rate,
                "bottlenecks": bottlenecks,
                "historical_comparison": historical_comparison,
                "action_items": action_items,
                "analysis_date": datetime.utcnow().isoformat(),
            }

        except Exception as e:
            logger.error("Failed to analyze sprint outcome", sprint_id=sprint.id, error=str(e))
            raise

    def _analyze_bottlenecks(self, sprint: Sprint) -> List[Dict]:
        """
        Analyze bottlenecks in sprint execution.

        Bottlenecks are identified by:
        - Issues that spent long time in specific status
        - Issues with many status transitions
        - Issues that were blocked
        """
        bottlenecks = []

        for issue in sprint.issues:
            # Calculate time in each status
            time_in_status = self._calculate_time_in_status(issue)

            # Find longest status
            if time_in_status:
                longest_status = max(time_in_status.items(), key=lambda x: x[1])
                status_name, hours = longest_status

                # If spent more than 3 days in a status, it's a bottleneck
                if hours > 72:
                    bottleneck = {
                        "issue_key": issue.key,
                        "issue_summary": issue.summary,
                        "bottleneck_status": status_name,
                        "hours_in_status": hours,
                        "days_in_status": hours / 24,
                        "story_points": issue.story_points or 0,
                        "assignee": issue.assignee,
                    }
                    bottlenecks.append(bottleneck)

        # Sort by time in status
        bottlenecks.sort(key=lambda x: x["hours_in_status"], reverse=True)

        return bottlenecks[:10]  # Return top 10 bottlenecks

    def _calculate_time_in_status(self, issue: Issue) -> Dict[str, float]:
        """
        Calculate time spent in each status.

        Args:
            issue: Issue to analyze

        Returns:
            Dictionary mapping status to hours spent
        """
        time_in_status = {}

        # Simplified calculation based on current status
        # In production, this would use issue history
        current_status = issue.status.value
        age_hours = issue.age_in_status()

        time_in_status[current_status] = age_hours

        return time_in_status

    def _compare_to_historical(
        self,
        sprint: Sprint,
        historical_sprints: List[Sprint],
    ) -> Dict:
        """
        Compare sprint metrics to historical data.

        Args:
            sprint: Current sprint
            historical_sprints: Previous sprints

        Returns:
            Dictionary with comparison data
        """
        if not historical_sprints:
            return {
                "comparison_available": False,
                "message": "No historical data available",
            }

        # Calculate average metrics from historical sprints
        avg_planned = sum(s.total_story_points() for s in historical_sprints) / len(
            historical_sprints
        )
        avg_delivered = sum(s.completed_story_points() for s in historical_sprints) / len(
            historical_sprints
        )
        avg_delivery_rate = (avg_delivered / avg_planned * 100) if avg_planned > 0 else 0

        # Current sprint metrics
        current_planned = sprint.total_story_points()
        current_delivered = sprint.completed_story_points()
        current_delivery_rate = (current_delivered / current_planned * 100) if current_planned > 0 else 0

        # Calculate variance
        planned_variance = ((current_planned - avg_planned) / avg_planned * 100) if avg_planned > 0 else 0
        delivered_variance = (
            (current_delivered - avg_delivered) / avg_delivered * 100
        ) if avg_delivered > 0 else 0
        delivery_rate_variance = current_delivery_rate - avg_delivery_rate

        return {
            "comparison_available": True,
            "historical_sprint_count": len(historical_sprints),
            "average_planned_points": avg_planned,
            "average_delivered_points": avg_delivered,
            "average_delivery_rate": avg_delivery_rate,
            "current_planned_points": current_planned,
            "current_delivered_points": current_delivered,
            "current_delivery_rate": current_delivery_rate,
            "planned_variance_percent": planned_variance,
            "delivered_variance_percent": delivered_variance,
            "delivery_rate_variance_percent": delivery_rate_variance,
            "trend": self._determine_trend(delivery_rate_variance),
        }

    def _determine_trend(self, delivery_rate_variance: float) -> str:
        """
        Determine trend based on delivery rate variance.

        Args:
            delivery_rate_variance: Variance in delivery rate

        Returns:
            Trend: "Improving", "Stable", or "Declining"
        """
        if delivery_rate_variance > 5:
            return "Improving"
        elif delivery_rate_variance < -5:
            return "Declining"
        else:
            return "Stable"

    def _generate_action_items(self, sprint: Sprint, bottlenecks: List[Dict]) -> List[Dict]:
        """
        Generate action items for next sprint.

        Args:
            sprint: Sprint being analyzed
            bottlenecks: Identified bottlenecks

        Returns:
            List of action items
        """
        action_items = []

        # Action item 1: Address top bottleneck
        if bottlenecks:
            top_bottleneck = bottlenecks[0]
            action_items.append(
                {
                    "priority": "High",
                    "action": f"Investigate bottleneck in {top_bottleneck['bottleneck_status']} status",
                    "context": f"Issue {top_bottleneck['issue_key']} spent {top_bottleneck['days_in_status']:.1f} days in {top_bottleneck['bottleneck_status']}",
                    "owner": top_bottleneck.get("assignee", "Team"),
                }
            )

        # Action item 2: Improve estimation if delivery rate is low
        delivered = sprint.completed_story_points()
        planned = sprint.total_story_points()
        delivery_rate = (delivered / planned * 100) if planned > 0 else 0

        if delivery_rate < 70:
            action_items.append(
                {
                    "priority": "High",
                    "action": "Review estimation accuracy",
                    "context": f"Delivery rate was {delivery_rate:.1f}%, consider more conservative estimates",
                    "owner": "Team",
                }
            )

        # Action item 3: Reduce scope creep if many unfinished issues
        unfinished = len([i for i in sprint.issues if not i.is_done()])
        if unfinished > 0:
            action_items.append(
                {
                    "priority": "Medium",
                    "action": "Improve scope management",
                    "context": f"{unfinished} issues not completed, consider stricter scope control",
                    "owner": "Scrum Master",
                }
            )

        return action_items

    def get_team_velocity(self, sprint: Sprint) -> float:
        """
        Get team velocity for sprint.

        Args:
            sprint: Sprint to analyze

        Returns:
            Velocity in story points
        """
        return sprint.completed_story_points()

    def get_team_capacity(self, sprint: Sprint) -> float:
        """
        Get team capacity for sprint.

        Args:
            sprint: Sprint to analyze

        Returns:
            Capacity in story points
        """
        return sprint.total_story_points()

    def get_completion_rate(self, sprint: Sprint) -> float:
        """
        Get completion rate for sprint.

        Args:
            sprint: Sprint to analyze

        Returns:
            Completion rate as percentage (0-100)
        """
        total = sprint.total_story_points()
        if total == 0:
            return 0.0

        completed = sprint.completed_story_points()
        return (completed / total) * 100

    def get_spillover_issues(self, sprint: Sprint) -> List[Issue]:
        """
        Get issues that spilled over from sprint.

        Args:
            sprint: Sprint to analyze

        Returns:
            List of spillover issues
        """
        return [issue for issue in sprint.issues if not issue.is_done()]

    def get_retrospective_summary(
        self,
        sprint: Sprint,
        historical_sprints: Optional[List[Sprint]] = None,
    ) -> Dict:
        """
        Get concise retrospective summary.

        Args:
            sprint: Sprint to analyze
            historical_sprints: Previous sprints for comparison

        Returns:
            Dictionary with summary data
        """
        analysis = self.analyze_sprint_outcome(sprint, historical_sprints)

        return {
            "sprint_name": analysis["sprint_name"],
            "planned_points": analysis["planned_story_points"],
            "delivered_points": analysis["delivered_story_points"],
            "delivery_rate": f"{analysis['delivery_rate']:.1f}%",
            "spillover_count": len(self.get_spillover_issues(sprint)),
            "top_bottleneck": analysis["bottlenecks"][0] if analysis["bottlenecks"] else None,
            "trend": analysis["historical_comparison"].get("trend", "Unknown"),
            "action_items": analysis["action_items"],
        }
