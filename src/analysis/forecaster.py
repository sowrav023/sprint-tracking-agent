"""Sprint forecasting and prediction."""

from datetime import datetime, timedelta
from typing import Dict, List, Optional

from src.logger import get_logger
from src.models import Issue, IssueStatus, Sprint

logger = get_logger(__name__)


class Forecaster:
    """Forecasts sprint completion and spillover."""

    def __init__(self, historical_velocity: Optional[float] = None):
        """
        Initialize forecaster.

        Args:
            historical_velocity: Average velocity from previous sprints
        """
        self.historical_velocity = historical_velocity or 0.0

    def predict_completion_probability(
        self,
        sprint: Sprint,
        velocity_trend: float = 0.0,
    ) -> float:
        """
        Predict probability of sprint completion.

        Formula:
        - Base: (completed_points / total_points) * 100
        - Velocity adjustment: +/- based on trend
        - Days remaining adjustment: penalty if < 3 days

        Args:
            sprint: Sprint to analyze
            velocity_trend: Velocity trend percentage

        Returns:
            Completion probability (0-100)
        """
        try:
            total_points = sprint.total_story_points()
            if total_points == 0:
                return 100.0

            completed_points = sprint.completed_story_points()
            remaining_points = total_points - completed_points

            # Base probability from completion percentage
            base_prob = (completed_points / total_points) * 100

            # Adjust for velocity trend
            if velocity_trend > 0:
                base_prob += min(10, velocity_trend / 10)
            else:
                base_prob += max(-20, velocity_trend / 5)

            # Adjust for days remaining
            days_remaining = sprint.days_remaining()
            if days_remaining <= 1:
                base_prob -= 10
            elif days_remaining <= 3:
                base_prob -= 5

            # Apply urgency weighting if sprint ending soon
            if days_remaining <= 2 and remaining_points > 0:
                # Estimate points per day needed
                points_per_day = remaining_points / max(1, days_remaining)

                # If historical velocity is available, compare
                if self.historical_velocity > 0:
                    daily_capacity = self.historical_velocity / 14  # Assuming 2-week sprints
                    if points_per_day > daily_capacity * 1.5:
                        base_prob -= 15

            probability = min(100, max(0, base_prob))

            logger.info(
                "Predicted completion probability",
                sprint_id=sprint.id,
                probability=probability,
                completed_points=completed_points,
                remaining_points=remaining_points,
                days_remaining=days_remaining,
            )

            return probability

        except Exception as e:
            logger.error(
                "Failed to predict completion probability",
                sprint_id=sprint.id,
                error=str(e),
            )
            raise

    def predict_spillover(self, sprint: Sprint) -> Dict:
        """
        Predict spillover issues and risk.

        Args:
            sprint: Sprint to analyze

        Returns:
            Dictionary with spillover predictions
        """
        try:
            at_risk_issues = self._identify_at_risk_issues(sprint)
            at_risk_issues_sorted = sorted(
                at_risk_issues,
                key=lambda x: x["spillover_probability"],
                reverse=True,
            )

            # Calculate total spillover points
            total_spillover_points = sum(issue["story_points"] for issue in at_risk_issues_sorted)

            # Classify spillover risk
            spillover_risk = self._classify_spillover_risk(
                at_risk_count=len(at_risk_issues_sorted),
                spillover_points=total_spillover_points,
                sprint=sprint,
            )

            logger.info(
                "Predicted spillover",
                sprint_id=sprint.id,
                at_risk_count=len(at_risk_issues_sorted),
                spillover_points=total_spillover_points,
                risk_level=spillover_risk,
            )

            return {
                "at_risk_issues": at_risk_issues_sorted,
                "total_at_risk_count": len(at_risk_issues_sorted),
                "total_spillover_points": total_spillover_points,
                "spillover_risk": spillover_risk,
            }

        except Exception as e:
            logger.error("Failed to predict spillover", sprint_id=sprint.id, error=str(e))
            raise

    def _identify_at_risk_issues(self, sprint: Sprint) -> List[Dict]:
        """
        Identify issues at risk of spillover.

        Criteria:
        - Not done
        - High story points
        - Low progress
        - Unassigned or overloaded assignee
        """
        at_risk = []
        days_remaining = sprint.days_remaining()

        for issue in sprint.issues:
            if issue.is_done():
                continue

            # Calculate risk score
            risk_score = 0.0

            # Factor 1: Story points (higher = more risk)
            story_points = issue.story_points or 0
            if story_points >= 8:
                risk_score += 30
            elif story_points >= 5:
                risk_score += 20
            elif story_points >= 3:
                risk_score += 10

            # Factor 2: Progress (no progress = more risk)
            if issue.status == IssueStatus.TODO:
                risk_score += 25
            elif issue.status == IssueStatus.IN_PROGRESS:
                risk_score += 10

            # Factor 3: Age (old issues = more risk)
            age_days = issue.age_in_status() / 24
            if age_days > 5:
                risk_score += 20
            elif age_days > 3:
                risk_score += 10

            # Factor 4: Assignee (unassigned = more risk)
            if not issue.assignee:
                risk_score += 15

            # Factor 5: Days remaining (fewer days = more risk)
            if days_remaining <= 1:
                risk_score += 20
            elif days_remaining <= 3:
                risk_score += 10

            # Calculate spillover probability
            spillover_probability = min(100, risk_score)

            # Only include if risk score > 30
            if spillover_probability > 30:
                at_risk.append(
                    {
                        "issue_key": issue.key,
                        "issue_summary": issue.summary,
                        "status": issue.status.value,
                        "story_points": story_points,
                        "assignee": issue.assignee,
                        "age_days": age_days,
                        "spillover_probability": spillover_probability,
                        "risk_factors": self._get_risk_factors(issue, days_remaining),
                    }
                )

        return at_risk

    def _get_risk_factors(self, issue: Issue, days_remaining: int) -> List[str]:
        """Get list of risk factors for an issue."""
        factors = []

        if (issue.story_points or 0) >= 8:
            factors.append("High story points")

        if issue.status == IssueStatus.TODO:
            factors.append("Not started")

        if issue.age_in_status() / 24 > 5:
            factors.append("Stagnant")

        if not issue.assignee:
            factors.append("Unassigned")

        if days_remaining <= 2:
            factors.append("Sprint ending soon")

        return factors

    def _classify_spillover_risk(
        self,
        at_risk_count: int,
        spillover_points: int,
        sprint: Sprint,
    ) -> str:
        """
        Classify spillover risk level.

        Args:
            at_risk_count: Number of at-risk issues
            spillover_points: Total story points at risk
            sprint: Sprint being analyzed

        Returns:
            Risk level: "Low", "Medium", or "High"
        """
        total_points = sprint.total_story_points()

        if total_points == 0:
            return "Low"

        spillover_percentage = (spillover_points / total_points) * 100

        # High risk if more than 30% of points are at risk
        if spillover_percentage > 30:
            return "High"

        # High risk if more than 5 issues at risk
        if at_risk_count > 5:
            return "High"

        # Medium risk if 15-30% of points are at risk
        if spillover_percentage > 15:
            return "Medium"

        # Medium risk if 3-5 issues at risk
        if at_risk_count >= 3:
            return "Medium"

        return "Low"

    def forecast_completion_date(self, sprint: Sprint) -> Optional[datetime]:
        """
        Forecast when sprint will be completed.

        Args:
            sprint: Sprint to analyze

        Returns:
            Estimated completion date or None if not predictable
        """
        try:
            total_points = sprint.total_story_points()
            completed_points = sprint.completed_story_points()
            remaining_points = total_points - completed_points

            if remaining_points <= 0:
                return datetime.utcnow()

            # Calculate daily velocity
            days_elapsed = (datetime.utcnow() - sprint.start_date).days
            if days_elapsed <= 0:
                return None

            daily_velocity = completed_points / days_elapsed

            if daily_velocity <= 0:
                return None

            # Estimate days to completion
            days_to_completion = remaining_points / daily_velocity

            # Forecast completion date
            forecast_date = datetime.utcnow() + timedelta(days=days_to_completion)

            # Cap at sprint end date
            if forecast_date > sprint.end_date:
                forecast_date = sprint.end_date

            return forecast_date

        except Exception as e:
            logger.error("Failed to forecast completion date", sprint_id=sprint.id, error=str(e))
            return None

    def get_forecast_summary(self, sprint: Sprint) -> Dict:
        """
        Get comprehensive forecast summary.

        Args:
            sprint: Sprint to analyze

        Returns:
            Dictionary with forecast data
        """
        try:
            completion_prob = self.predict_completion_probability(sprint)
            spillover = self.predict_spillover(sprint)
            forecast_date = self.forecast_completion_date(sprint)

            return {
                "completion_probability": completion_prob,
                "spillover": spillover,
                "forecast_completion_date": forecast_date.isoformat() if forecast_date else None,
                "days_remaining": sprint.days_remaining(),
                "total_points": sprint.total_story_points(),
                "completed_points": sprint.completed_story_points(),
                "remaining_points": sprint.total_story_points() - sprint.completed_story_points(),
            }

        except Exception as e:
            logger.error("Failed to get forecast summary", sprint_id=sprint.id, error=str(e))
            raise
