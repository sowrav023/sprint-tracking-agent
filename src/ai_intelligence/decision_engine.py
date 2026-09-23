"""Decision Engine - Synthesize recommendations and action plans."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional

from src.logger import get_logger
from src.ai_intelligence.models import (
    AnalyticsSnapshot,
    ContextAnalysis,
    ActionPlan,
    Recommendation,
    RiskLevel,
    TrendDirection,
)

logger = get_logger(__name__)


class DecisionEngine:
    """Synthesize AI analysis into actionable recommendations and plans."""

    def __init__(
        self,
    ):
        """Initialize decision engine."""
        pass

    def generate_recommendations(
        self,
        snapshot: AnalyticsSnapshot,
        context: ContextAnalysis,
    ) -> List[Recommendation]:
        """Generate prioritized recommendations."""

        recommendations: List[Recommendation] = []

        # Critical blockers - immediate action
        if context.risk_profile.overall_risk_level in (
            RiskLevel.CRITICAL,
            RiskLevel.HIGH,
        ):
            recommendations.extend(
                self._generate_blocker_recommendations(snapshot, context),
            )

        # Velocity and execution issues
        if (
            context.trend_analysis.velocity_trend
            == TrendDirection.DEGRADING
        ):
            recommendations.extend(
                self._generate_velocity_recommendations(snapshot, context),
            )

        # Completion risk
        if snapshot.predicted_completion_probability < 60:
            recommendations.extend(
                self._generate_completion_recommendations(
                    snapshot,
                    context,
                ),
            )

        # Team capacity
        if snapshot.team_workload_balance < 0.65:
            recommendations.extend(
                self._generate_capacity_recommendations(snapshot, context),
            )

        # Anomalies
        if context.anomaly_report.anomaly_count > 0:
            recommendations.extend(
                self._generate_anomaly_recommendations(snapshot, context),
            )

        # Preventive measures
        recommendations.extend(
            self._generate_preventive_recommendations(snapshot, context),
        )

        # Sort by priority
        recommendations.sort(key=lambda r: r.priority)

        return recommendations

    def generate_action_plan(
        self,
        snapshot: AnalyticsSnapshot,
        context: ContextAnalysis,
        recommendations: List[Recommendation],
    ) -> ActionPlan:
        """Synthesize action plan from recommendations."""

        # Categorize recommendations by urgency
        immediate = [r for r in recommendations if r.priority <= 2]
        short_term = [r for r in recommendations if 2 < r.priority <= 4]
        preventive = [r for r in recommendations if r.priority == 5]

        # Generate success criteria
        success_criteria = self._generate_success_criteria(
            snapshot,
            context,
        )

        # Generate metrics to monitor
        metrics_to_monitor = self._generate_metrics_to_monitor(
            snapshot,
            context,
        )

        plan = ActionPlan(
            sprint_id=snapshot.sprint_id,
            generated_at=datetime.utcnow(),
            immediate_actions=immediate,
            short_term_actions=short_term,
            preventive_actions=preventive,
            success_criteria=success_criteria,
            key_metrics_to_monitor=metrics_to_monitor,
        )

        logger.info(
            f"Action plan generated",
            sprint_id=snapshot.sprint_id,
            immediate_count=len(immediate),
            short_term_count=len(short_term),
            preventive_count=len(preventive),
        )

        return plan

    def _generate_blocker_recommendations(
        self,
        snapshot: AnalyticsSnapshot,
        context: ContextAnalysis,
    ) -> List[Recommendation]:
        """Generate blocker-related recommendations."""

        recommendations = []

        if snapshot.blocker_count > 0:
            recommendations.append(
                Recommendation(
                    recommendation_id="BLOCKER_001",
                    priority=1,
                    category="CRITICAL",
                    action="Establish blocker resolution task force",
                    rationale=(
                        f"With {snapshot.blocker_count} active blockers, "
                        f"a dedicated team is needed to resolve them quickly"
                    ),
                    expected_impact=(
                        f"Reduce blocker resolution time by 40-50%, "
                        f"improving completion probability"
                    ),
                    urgency="IMMEDIATE",
                    target_issues=[
                        blocker.get("issue_key", "")
                        for blocker in snapshot.blockers[:3]
                    ],
                    responsible_parties=["Tech Lead", "Product Owner"],
                )
            )

            recommendations.append(
                Recommendation(
                    recommendation_id="BLOCKER_002",
                    priority=1,
                    category="CRITICAL",
                    action="Daily blocker status sync (standup + 1hr)",
                    rationale=(
                        "Blocking issues require constant attention "
                        "to identify and resolve dependencies"
                    ),
                    expected_impact="Reduce blocker lifecycle by 1-2 days",
                    urgency="IMMEDIATE",
                    target_issues=[
                        blocker.get("issue_key", "")
                        for blocker in snapshot.blockers
                    ],
                    responsible_parties=[
                        "Scrum Master",
                        "Tech Lead",
                    ],
                )
            )

        return recommendations

    def _generate_velocity_recommendations(
        self,
        snapshot: AnalyticsSnapshot,
        context: ContextAnalysis,
    ) -> List[Recommendation]:
        """Generate velocity optimization recommendations."""

        recommendations = []

        recommendations.append(
            Recommendation(
                recommendation_id="VELOCITY_001",
                priority=2,
                category="EXECUTION",
                action="Implement WIP (work-in-progress) limits",
                rationale=(
                    "Velocity degradation often indicates too much "
                    "parallel work and context switching"
                ),
                expected_impact=(
                    "Improve focus and reduce multitasking overhead, "
                    "recovering 10-15% velocity"
                ),
                urgency="HIGH",
                target_issues=[],
                responsible_parties=["Scrum Master", "Team"],
            )
        )

        recommendations.append(
            Recommendation(
                recommendation_id="VELOCITY_002",
                priority=2,
                category="EXECUTION",
                action="Review and remove low-value work",
                rationale=(
                    "Degrading velocity suggests focus on non-critical items"
                ),
                expected_impact=(
                    "Refocus team on high-impact work, improving velocity"
                ),
                urgency="HIGH",
                target_issues=[],
                responsible_parties=["Product Owner", "Scrum Master"],
            )
        )

        return recommendations

    def _generate_completion_recommendations(
        self,
        snapshot: AnalyticsSnapshot,
        context: ContextAnalysis,
    ) -> List[Recommendation]:
        """Generate completion-focused recommendations."""

        recommendations = []

        remaining_pct = 100 - snapshot.completion_percentage
        days_left = max(1, snapshot.days_remaining)
        required_daily_rate = remaining_pct / days_left

        recommendations.append(
            Recommendation(
                recommendation_id="COMPLETION_001",
                priority=2,
                category="EXECUTION",
                action=(
                    f"Accelerate delivery pace to {required_daily_rate:.1f}% "
                    f"per day"
                ),
                rationale=(
                    f"At current pace ({snapshot.completion_percentage:.0f}% "
                    f"done), completion requires {required_daily_rate:.1f}% "
                    f"daily delivery with {days_left} days left"
                ),
                expected_impact=(
                    f"Achieve sprint completion target with margin"
                ),
                urgency="HIGH",
                target_issues=[],
                responsible_parties=["Team", "Scrum Master"],
            )
        )

        if snapshot.days_remaining <= 2:
            recommendations.append(
                Recommendation(
                    recommendation_id="COMPLETION_002",
                    priority=1,
                    category="CRITICAL",
                    action="Scope triage - prioritize must-have items",
                    rationale=(
                        "With {snapshot.days_remaining} days remaining, "
                        "hard priority decisions required"
                    ),
                    expected_impact=(
                        "Maximize value delivery within time constraint"
                    ),
                    urgency="IMMEDIATE",
                    target_issues=[],
                    responsible_parties=["Product Owner"],
                )
            )

        return recommendations

    def _generate_capacity_recommendations(
        self,
        snapshot: AnalyticsSnapshot,
        context: ContextAnalysis,
    ) -> List[Recommendation]:
        """Generate team capacity recommendations."""

        recommendations = []

        recommendations.append(
            Recommendation(
                recommendation_id="CAPACITY_001",
                priority=3,
                category="TEAM",
                action=(
                    "Rebalance workload across team "
                    f"(current balance: {snapshot.team_workload_balance:.2f})"
                ),
                rationale=(
                    "Uneven workload distribution leads to bottlenecks "
                    "and burnout"
                ),
                expected_impact=(
                    "Improve parallel execution and reduce idle capacity, "
                    "increasing overall throughput"
                ),
                urgency="MEDIUM",
                target_issues=[],
                responsible_parties=["Scrum Master", "Team Lead"],
            )
        )

        recommendations.append(
            Recommendation(
                recommendation_id="CAPACITY_002",
                priority=3,
                category="TEAM",
                action="Identify and remove blocking dependencies",
                rationale=(
                    "Uneven workload often stems from blocking on others' work"
                ),
                expected_impact=(
                    "Unblock parallel work streams, improving capacity utilization"
                ),
                urgency="MEDIUM",
                target_issues=[],
                responsible_parties=["Tech Lead"],
            )
        )

        return recommendations

    def _generate_anomaly_recommendations(
        self,
        snapshot: AnalyticsSnapshot,
        context: ContextAnalysis,
    ) -> List[Recommendation]:
        """Generate recommendations for detected anomalies."""

        recommendations = []

        for anomaly in context.anomaly_report.anomalies_detected[:3]:
            anomaly_type = anomaly.get("type", "")
            severity = anomaly.get("severity", "")

            priority = (
                1 if severity == "CRITICAL" else 2 if severity == "HIGH" else 3
            )

            recommendations.append(
                Recommendation(
                    recommendation_id=f"ANOMALY_{anomaly_type}",
                    priority=priority,
                    category="ANOMALY",
                    action=(
                        f"Investigate and mitigate: {anomaly.get('description', anomaly_type)}"
                    ),
                    rationale=(
                        f"Unusual pattern detected: {anomaly.get('description', '')}"
                    ),
                    expected_impact=(
                        f"Reduce {anomaly_type} impact and restore normal execution"
                    ),
                    urgency=(
                        "IMMEDIATE"
                        if severity == "CRITICAL"
                        else "HIGH"
                        if severity == "HIGH"
                        else "MEDIUM"
                    ),
                    target_issues=[],
                    responsible_parties=["Tech Lead"],
                )
            )

        return recommendations

    def _generate_preventive_recommendations(
        self,
        snapshot: AnalyticsSnapshot,
        context: ContextAnalysis,
    ) -> List[Recommendation]:
        """Generate preventive recommendations for next sprint."""

        recommendations = []

        recommendations.append(
            Recommendation(
                recommendation_id="PREVENTIVE_001",
                priority=4,
                category="PROCESS",
                action="Implement mid-sprint checkpoint reviews",
                rationale=(
                    "Early detection of issues allows for faster correction"
                ),
                expected_impact=(
                    "Reduce sprint surprises by 30-40%, improve predictability"
                ),
                urgency="LOW",
                target_issues=[],
                responsible_parties=["Scrum Master"],
            )
        )

        recommendations.append(
            Recommendation(
                recommendation_id="PREVENTIVE_002",
                priority=5,
                category="PROCESS",
                action="Refine velocity baseline and estimation accuracy",
                rationale=(
                    "Improve prediction accuracy for future sprint planning"
                ),
                expected_impact=(
                    "Better sprint commitments, improved success rate"
                ),
                urgency="LOW",
                target_issues=[],
                responsible_parties=["Scrum Master", "Team"],
            )
        )

        return recommendations

    def _generate_success_criteria(
        self,
        snapshot: AnalyticsSnapshot,
        context: ContextAnalysis,
    ) -> List[str]:
        """Generate success criteria for the action plan."""

        criteria = []

        # Blocker criteria
        if snapshot.blocker_count > 0:
            criteria.append(
                f"Resolve {min(2, snapshot.blocker_count)} critical blockers "
                f"within 24 hours"
            )

        # Completion criteria
        remaining = 100 - snapshot.completion_percentage
        criteria.append(
            f"Achieve {min(100, snapshot.completion_percentage + 30)}% "
            f"sprint completion"
        )

        # Velocity criteria
        if context.trend_analysis.velocity_trend == TrendDirection.DEGRADING:
            criteria.append(
                "Reverse velocity degradation trend by end of sprint"
            )

        # Health criteria
        if snapshot.health_score < 70:
            criteria.append(
                f"Improve health score from {snapshot.health_score} to 75+"
            )

        criteria.append("Maintain team morale and prevent burnout")

        return criteria

    def _generate_metrics_to_monitor(
        self,
        snapshot: AnalyticsSnapshot,
        context: ContextAnalysis,
    ) -> List[str]:
        """Generate key metrics to monitor."""

        metrics = [
            "Daily completion rate (%)",
            "Active blocker count",
            "Team workload balance",
            "Velocity trend",
            "Health score progression",
        ]

        if snapshot.stagnant_count > 0:
            metrics.append("Stagnant issue resolution rate")

        if snapshot.team_workload_balance < 0.7:
            metrics.append("Individual team member utilization")

        metrics.append("Risk score trajectory")

        return metrics
