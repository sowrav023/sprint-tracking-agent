"""Predictive Intelligence - Forward-looking forecasts and scenario analysis."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

from src.logger import get_logger
from src.ai_intelligence.models import (
    AnalyticsSnapshot,
    ContextAnalysis,
    Prediction,
    Scenario,
)

logger = get_logger(__name__)


class PredictiveIntelligence:
    """Generate predictions, scenarios, and forward-looking intelligence."""

    def __init__(
        self,
        calibration_data: Optional[Dict[str, Any]] = None,
    ):
        """Initialize predictive models."""
        self.calibration_data = calibration_data or {}

    def generate_predictions(
        self,
        snapshot: AnalyticsSnapshot,
        context: ContextAnalysis,
    ) -> List[Prediction]:
        """Generate key predictions for sprint outcome."""
        predictions = []

        # Completion prediction
        completion_pred = self._predict_completion(snapshot, context)
        predictions.append(completion_pred)

        # Spillover prediction
        spillover_pred = self._predict_spillover_detail(snapshot, context)
        predictions.append(spillover_pred)

        # Issue resolution timeline
        resolution_pred = self._predict_resolution_timeline(snapshot, context)
        predictions.append(resolution_pred)

        # Team velocity next period
        velocity_pred = self._predict_velocity_next_period(snapshot, context)
        predictions.append(velocity_pred)

        # Blocker emergence
        blocker_pred = self._predict_blocker_emergence(snapshot, context)
        predictions.append(blocker_pred)

        return predictions

    def generate_scenarios(
        self,
        snapshot: AnalyticsSnapshot,
        context: ContextAnalysis,
    ) -> List[Scenario]:
        """Generate scenario analysis."""
        scenarios = []

        # Best case
        scenarios.append(
            self._scenario_best_case(snapshot, context),
        )

        # Nominal case
        scenarios.append(
            self._scenario_nominal_case(snapshot, context),
        )

        # Worst case
        scenarios.append(
            self._scenario_worst_case(snapshot, context),
        )

        # Intervention case
        scenarios.append(
            self._scenario_with_intervention(snapshot, context),
        )

        return scenarios

    def _predict_completion(
        self,
        snapshot: AnalyticsSnapshot,
        context: ContextAnalysis,
    ) -> Prediction:
        """Predict final completion probability."""

        base_prob = snapshot.predicted_completion_probability

        # Adjust based on trend
        if (
            context.trend_analysis.completion_trend.value == "IMPROVING"
        ):
            base_prob *= 1.15
        elif (
            context.trend_analysis.completion_trend.value == "DEGRADING"
        ):
            base_prob *= 0.85

        # Adjust based on time remaining
        if snapshot.days_remaining <= 1:
            # Almost done - hard to improve
            if base_prob > 70:
                base_prob = min(100, base_prob + 5)
            else:
                base_prob = min(100, base_prob - 15)

        confidence = 0.85 if snapshot.days_remaining > 2 else 0.7

        return Prediction(
            prediction_type="completion_probability",
            prediction_value=round(min(100, max(0, base_prob)), 1),
            confidence=confidence,
            reasoning=(
                f"Based on current {snapshot.completion_percentage:.1f}% "
                f"completion and {context.trend_analysis.completion_trend.value} "
                f"trend with {snapshot.days_remaining} days remaining"
            ),
            based_on_factors=[
                "Current completion rate",
                "Velocity trend",
                "Blocker count",
                "Days remaining",
                "Historical velocity",
            ],
        )

    def _predict_spillover_detail(
        self,
        snapshot: AnalyticsSnapshot,
        context: ContextAnalysis,
    ) -> Prediction:
        """Predict detailed spillover."""

        if snapshot.total_issues == 0:
            return Prediction(
                prediction_type="spillover_issues",
                prediction_value=0,
                confidence=1.0,
                reasoning="No issues in sprint",
                based_on_factors=[],
            )

        # Calculate remaining work
        remaining_issues = snapshot.total_issues - snapshot.completed_issues
        remaining_sp = (
            snapshot.planned_story_points
            - snapshot.completed_story_points
        )

        # Estimate completion rate
        if snapshot.days_remaining > 0:
            daily_completion_rate = (
                snapshot.completed_issues / (
                    max(1, snapshot.planned_story_points / 7)
                )  # Assume week sprint
            )

            projected_spillover = max(
                0,
                remaining_issues - (
                    daily_completion_rate * snapshot.days_remaining
                ),
            )
        else:
            projected_spillover = remaining_issues

        confidence = 0.8 if snapshot.days_remaining > 1 else 0.6

        return Prediction(
            prediction_type="spillover_issues",
            prediction_value={
                "estimated_count": int(max(0, projected_spillover)),
                "estimated_story_points": int(
                    max(0, remaining_sp * 0.8),
                ),
                "probability": round(
                    (projected_spillover / max(1, remaining_issues))
                    * 100,
                    1,
                ),
            },
            confidence=confidence,
            reasoning=(
                f"Estimated {int(projected_spillover)} of "
                f"{remaining_issues} remaining issues will spill over"
            ),
            based_on_factors=[
                "Remaining work",
                "Current pace",
                "Days remaining",
                "Historical velocity",
            ],
        )

    def _predict_resolution_timeline(
        self,
        snapshot: AnalyticsSnapshot,
        context: ContextAnalysis,
    ) -> Prediction:
        """Predict blocker resolution timeline."""

        if snapshot.blocker_count == 0:
            return Prediction(
                prediction_type="blocker_resolution_timeline",
                prediction_value="No blockers",
                confidence=1.0,
                reasoning="No active blockers detected",
                based_on_factors=[],
            )

        # Estimate resolution time based on historical patterns
        # Default: assume 2-3 days per blocker if no historical data
        avg_resolution_days = self.calibration_data.get(
            "avg_blocker_resolution_days",
            2.5,
        )
        estimated_days = snapshot.blocker_count * avg_resolution_days

        if estimated_days > snapshot.days_remaining:
            impact = "CRITICAL - Blockers will likely delay sprint"
        elif estimated_days > snapshot.days_remaining * 0.5:
            impact = "HIGH - Blockers may require extended effort"
        else:
            impact = "MANAGEABLE - Blockers addressable within sprint"

        confidence = 0.7

        return Prediction(
            prediction_type="blocker_resolution_timeline",
            prediction_value={
                "estimated_days": round(estimated_days, 1),
                "impact_assessment": impact,
                "blocker_count": snapshot.blocker_count,
            },
            confidence=confidence,
            reasoning=(
                f"With {snapshot.blocker_count} blockers at "
                f"~{avg_resolution_days} days each, "
                f"expect ~{estimated_days:.1f} days to resolution"
            ),
            based_on_factors=[
                "Blocker count",
                "Historical resolution rate",
                "Blocker complexity",
                "Team availability",
            ],
        )

    def _predict_velocity_next_period(
        self,
        snapshot: AnalyticsSnapshot,
        context: ContextAnalysis,
    ) -> Prediction:
        """Predict team velocity for next sprint."""

        # Use actual completion as baseline
        current_velocity = snapshot.completed_story_points or 0

        # Adjust based on trend
        if (
            context.trend_analysis.velocity_trend.value == "IMPROVING"
        ):
            next_velocity = current_velocity * 1.1
        elif (
            context.trend_analysis.velocity_trend.value == "DEGRADING"
        ):
            next_velocity = current_velocity * 0.85
        else:
            next_velocity = current_velocity

        # Cap adjustment
        next_velocity = max(0, next_velocity)

        confidence = 0.65  # Velocity is notoriously hard to predict

        return Prediction(
            prediction_type="next_sprint_velocity",
            prediction_value={
                "predicted_story_points": round(next_velocity, 1),
                "trend_adjusted": (
                    context.trend_analysis.velocity_trend.value
                ),
                "confidence_range": (
                    round(next_velocity * 0.85, 1),
                    round(next_velocity * 1.15, 1),
                ),
            },
            confidence=confidence,
            reasoning=(
                f"Current velocity is {current_velocity:.0f}sp with "
                f"{context.trend_analysis.velocity_trend.value} trend"
            ),
            based_on_factors=[
                "Current sprint velocity",
                "Velocity trend",
                "Team composition changes",
                "Planned work changes",
            ],
        )

    def _predict_blocker_emergence(
        self,
        snapshot: AnalyticsSnapshot,
        context: ContextAnalysis,
    ) -> Prediction:
        """Predict if new blockers will emerge."""

        risk_score = context.risk_profile.risk_score

        if risk_score > 75:
            probability = 0.8
            assessment = "HIGH - Expect new blockers"
        elif risk_score > 55:
            probability = 0.5
            assessment = "MODERATE - Some blocker risk"
        elif risk_score > 35:
            probability = 0.3
            assessment = "LOW - Unlikely to have new blockers"
        else:
            probability = 0.1
            assessment = "MINIMAL"

        confidence = 0.72

        return Prediction(
            prediction_type="blocker_emergence",
            prediction_value={
                "probability": round(probability * 100, 1),
                "assessment": assessment,
                "current_blockers": snapshot.blocker_count,
            },
            confidence=confidence,
            reasoning=(
                f"Risk score of {risk_score:.0f} suggests "
                f"{assessment.lower()} for new blocker emergence"
            ),
            based_on_factors=[
                "Overall risk score",
                "Blocker trend",
                "Team capacity",
                "Planned vs. actual work",
            ],
        )

    def _scenario_best_case(
        self,
        snapshot: AnalyticsSnapshot,
        context: ContextAnalysis,
    ) -> Scenario:
        """Best case scenario."""

        remaining_work_pct = 100 - snapshot.completion_percentage
        best_case_daily_rate = 30  # Optimistic completion rate

        days_to_complete = remaining_work_pct / best_case_daily_rate
        impact = max(0, days_to_complete - snapshot.days_remaining)

        return Scenario(
            scenario_name="Best Case",
            probability=0.2,
            expected_outcome=(
                f"All remaining work completes on time. "
                f"No additional blockers emerge. "
                f"Team maintains optimal velocity."
            ),
            contributing_factors=[
                "Blockers resolve quickly",
                "Team maintains peak performance",
                "No scope creep",
                "Minimal context switching",
            ],
            timeline_impact_days=int(max(0, -2)),  # Finish early
        )

    def _scenario_nominal_case(
        self,
        snapshot: AnalyticsSnapshot,
        context: ContextAnalysis,
    ) -> Scenario:
        """Nominal/expected scenario."""

        remaining_work_pct = 100 - snapshot.completion_percentage
        nominal_daily_rate = 15
        days_to_complete = remaining_work_pct / nominal_daily_rate

        impact = max(0, days_to_complete - snapshot.days_remaining)

        return Scenario(
            scenario_name="Nominal Case",
            probability=0.5,
            expected_outcome=(
                f"Work completes as planned with normal velocity. "
                f"Some minor blockers but manageable. "
                f"Minor spillover possible."
            ),
            contributing_factors=[
                "Current pace continues",
                "1-2 new blockers emerge",
                "Minor scope adjustments",
                "Normal team dynamics",
            ],
            timeline_impact_days=int(impact),
        )

    def _scenario_worst_case(
        self,
        snapshot: AnalyticsSnapshot,
        context: ContextAnalysis,
    ) -> Scenario:
        """Worst case scenario."""

        return Scenario(
            scenario_name="Worst Case",
            probability=0.15,
            expected_outcome=(
                f"Significant spillover occurs. "
                f"Multiple blockers emerge and persist. "
                f"Team velocity degradation."
            ),
            contributing_factors=[
                "Multiple critical blockers",
                "Team availability reduced",
                "Major scope creep",
                "Integration issues",
            ],
            timeline_impact_days=int(
                max(5, snapshot.days_remaining + 3),
            ),
        )

    def _scenario_with_intervention(
        self,
        snapshot: AnalyticsSnapshot,
        context: ContextAnalysis,
    ) -> Scenario:
        """Scenario if recommended actions are taken."""

        # Assume interventions improve velocity by 20%
        intervention_velocity_boost = 1.2
        risk_mitigation = 0.7  # 30% risk reduction

        improved_completion = min(
            100,
            snapshot.completion_percentage
            + (snapshot.days_remaining * 15 * intervention_velocity_boost),
        )

        impact = max(0, 100 - improved_completion)

        return Scenario(
            scenario_name="With Recommended Actions",
            probability=0.4 if context.risk_profile.risk_score > 60 else 0.2,
            expected_outcome=(
                f"Implementing recommended actions improves completion to "
                f"{improved_completion:.0f}%. "
                f"Blocker risk reduced by {(1-risk_mitigation)*100:.0f}%. "
                f"Better sprint outcome."
            ),
            contributing_factors=[
                "Immediate blocker resolution",
                "Priority prioritization",
                "Resource reallocation",
                "Scope management",
            ],
            timeline_impact_days=int(max(0, 5 - snapshot.days_remaining)),
        )
