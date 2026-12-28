"""Analytics Aggregator - Unified collection from all analysis modules."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional

from src.analysis.blocker_detector import BlockerDetector
from src.analysis.forecaster import Forecaster
from src.analysis.health_calculator import HealthCalculator
from src.analysis.retrospective_analyzer import RetrospectiveAnalyzer
from src.logger import get_logger
from src.models import Sprint
from src.ai_intelligence.models import AnalyticsSnapshot

logger = get_logger(__name__)


def _get_status_value(issue: Any) -> str:
    """Return normalized issue status, supporting Enum and string values."""
    status = getattr(issue, "status", "unknown")
    return str(getattr(status, "value", status)).strip().lower()


class AnalyticsAggregator:
    """Aggregates results from all analysis modules into unified snapshot."""

    def __init__(
        self,
        historical_velocity: Optional[float] = None,
    ):
        """Initialize with analysis module instances."""
        self.health_calculator = HealthCalculator(
            historical_velocity=historical_velocity or 0.0,
        )
        self.blocker_detector = BlockerDetector()
        self.forecaster = Forecaster(
            historical_velocity=historical_velocity or 0.0,
        )
        self.retrospective_analyzer = RetrospectiveAnalyzer()

    def aggregate(
        self,
        sprint: Sprint,
    ) -> AnalyticsSnapshot:
        """Aggregate all analysis modules into single snapshot."""
        try:
            logger.info(
                f"Aggregating analytics for sprint {sprint.id}",
            )

            # Health Analysis
            health_data = self.health_calculator.calculate_health(sprint)

            # Blocker Detection
            blockers = self.blocker_detector.detect_blockers(sprint)
            stagnant_issues = self._extract_stagnant(blockers)

            # Forecasting
            completion_prob = (
                self.forecaster.predict_completion_probability(sprint)
            )
            spillover_data = self.forecaster.predict_spillover(sprint)
            at_risk_issues = self.forecaster._identify_at_risk_issues(sprint)

            # Retrospective (patterns)
            bottlenecks = self._extract_bottlenecks(sprint)
            execution_trends = self._extract_execution_trends(sprint)

            # Extract state metadata
            issues = getattr(sprint, "issues", [])
            days_remaining = getattr(sprint, "days_remaining", 0)
            if callable(days_remaining):
                days_remaining = days_remaining()

            completed_count = sum(
                1
                for issue in issues
                if _get_status_value(issue) in {"done", "closed", "resolved"}
            )

            story_points = [
                getattr(issue, "story_points", 0) or 0
                for issue in issues
            ]
            planned_sp = sum(story_points)
            completed_sp = sum(
                story_points[i]
                for i, issue in enumerate(issues)
                if _get_status_value(issue) in {"done", "closed", "resolved"}
            )

            snapshot = AnalyticsSnapshot(
                sprint_id=str(sprint.id),
                board_id=str(getattr(sprint, "board_id", "")),
                generated_at=datetime.utcnow(),
                # Health metrics
                health_score=int(health_data.health_score),
                health_classification=health_data.classification,
                completion_percentage=float(
                    health_data.completion_percentage,
                ),
                velocity_trend=float(health_data.velocity_trend),
                team_workload_balance=float(
                    health_data.team_workload_balance,
                ),
                spillover_risk=health_data.spillover_risk,
                completion_probability=float(
                    health_data.completion_probability,
                ),
                # Blocker metrics
                blockers=blockers,
                blocker_count=len(blockers),
                stagnant_issues=stagnant_issues,
                stagnant_count=len(stagnant_issues),
                # Forecast metrics
                predicted_completion_probability=float(completion_prob),
                at_risk_issues=at_risk_issues,
                # Retrospective metrics
                bottleneck_issues=bottlenecks,
                execution_trends=execution_trends,
                # State metadata
                days_remaining=int(days_remaining),
                planned_story_points=int(planned_sp),
                completed_story_points=int(completed_sp),
                total_issues=len(issues),
                completed_issues=completed_count,
            )

            logger.info(
                f"Analytics aggregation complete",
                health_score=snapshot.health_score,
                blocker_count=snapshot.blocker_count,
            )

            return snapshot

        except Exception as e:
            logger.error(
                f"Error aggregating analytics: {str(e)}",
                exc_info=True,
            )
            raise

    def _extract_stagnant(
        self,
        blockers: List[Dict],
    ) -> List[Dict[str, Any]]:
        """Extract stagnant issues from blocker data."""
        stagnant = []
        for blocker in blockers:
            blocker_type = blocker.get("type", "").lower()
            if "stagnation" in blocker_type or "stale" in blocker_type:
                stagnant.append(blocker)
        return stagnant

    def _extract_bottlenecks(
        self,
        sprint: Sprint,
    ) -> List[Dict[str, Any]]:
        """Extract bottleneck issues from sprint."""
        try:
            bottleneck_data = (
                self.retrospective_analyzer._analyze_bottlenecks(sprint)
            )
            return bottleneck_data
        except Exception:
            return []

    def _extract_execution_trends(
        self,
        sprint: Sprint,
    ) -> Dict[str, Any]:
        """Extract execution trends."""
        try:
            issues = getattr(sprint, "issues", [])
            total = len(issues)

            if total == 0:
                return {}

            trends = {}

            # Status distribution
            status_dist = {}
            for issue in issues:
                status = _get_status_value(issue)
                status_dist[status] = status_dist.get(status, 0) + 1

            trends["status_distribution"] = status_dist

            # Priority distribution
            priority_dist = {}
            for issue in issues:
                priority = str(
                    getattr(issue, "priority", "medium"),
                ).lower()
                priority_dist[priority] = priority_dist.get(priority, 0) + 1

            trends["priority_distribution"] = priority_dist

            # Assignee distribution
            assignee_dist = {}
            for issue in issues:
                assignee = getattr(issue, "assignee", "unassigned")
                assignee_dist[assignee] = assignee_dist.get(assignee, 0) + 1

            trends["assignee_distribution"] = assignee_dist

            return trends

        except Exception:
            return {}
