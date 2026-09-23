"""AI Intelligence Core Engine - Orchestrates all AI layers."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional

from src.logger import get_logger
from src.models import Sprint
from src.state_manager import SprintStateManager
from src.ai_intelligence.analytics_aggregator import AnalyticsAggregator
from src.ai_intelligence.contextual_reasoning import ContextualReasoningEngine
from src.ai_intelligence.predictive_models import PredictiveIntelligence
from src.ai_intelligence.adaptive_learner import AdaptiveLearner
from src.ai_intelligence.decision_engine import DecisionEngine
from src.ai_intelligence.models import (
    AnalyticsSnapshot,
    IntelligenceReport,
)

logger = get_logger(__name__)


class AIIntelligenceEngine:
    """
    Multi-layer AI Intelligence Engine.

    Orchestrates all AI analysis layers on top of existing analysis
    and state management without rewriting any existing components.

    Layers:
    1. Analytics Aggregator - Unified collection from all analysis modules
    2. Contextual Reasoning - Pattern recognition and multi-dimensional analysis
    3. Predictive Intelligence - Forward-looking forecasts and scenarios
    4. Adaptive Learner - Calibration and continuous improvement
    5. Decision Engine - Actionable recommendations and plans
    """

    def __init__(
        self,
        state_manager: SprintStateManager,
        historical_velocity: Optional[float] = None,
    ):
        """Initialize AI Intelligence Engine."""

        self.state_manager = state_manager

        # Initialize layers
        self.aggregator = AnalyticsAggregator(
            historical_velocity=historical_velocity,
        )
        self.reasoning_engine = ContextualReasoningEngine(
            state_manager=state_manager,
        )
        self.predictive_engine = PredictiveIntelligence()
        self.learner = AdaptiveLearner()
        self.decision_engine = DecisionEngine()

        # Caches
        self._snapshot_cache: Dict[str, AnalyticsSnapshot] = {}
        self._historical_snapshots: Dict[str, List[AnalyticsSnapshot]] = {}

        logger.info("AI Intelligence Engine initialized")

    def generate_report(
        self,
        sprint: Sprint,
    ) -> IntelligenceReport:
        """Generate comprehensive AI Intelligence Report."""

        try:
            sprint_id = str(sprint.id)
            board_id = str(getattr(sprint, "board_id", ""))

            logger.info(
                f"Generating AI Intelligence Report",
                sprint_id=sprint_id,
                board_id=board_id,
            )

            # Layer 1: Analytics Aggregation
            snapshot = self.aggregator.aggregate(sprint)
            self._update_snapshot_cache(sprint_id, snapshot)

            # Layer 2: Contextual Reasoning
            historical = self._get_historical_snapshots(sprint_id)
            context_analysis = self.reasoning_engine.analyze(
                snapshot,
                historical,
            )

            # Layer 3: Predictive Intelligence
            predictions = self.predictive_engine.generate_predictions(
                snapshot,
                context_analysis,
            )
            scenarios = self.predictive_engine.generate_scenarios(
                snapshot,
                context_analysis,
            )

            # Layer 4: Adaptive Learning (calibration)
            calibrated_predictions = [
                self.learner.get_calibrated_prediction(p) for p in predictions
            ]

            # Layer 5: Decision Engine
            recommendations = self.decision_engine.generate_recommendations(
                snapshot,
                context_analysis,
            )
            action_plan = self.decision_engine.generate_action_plan(
                snapshot,
                context_analysis,
                recommendations,
            )

            # Generate executive summary
            executive_summary = self._generate_executive_summary(
                snapshot,
                context_analysis,
                predictions,
                scenarios,
                recommendations,
            )

            # Compile report
            report = IntelligenceReport(
                sprint_id=sprint_id,
                board_id=board_id,
                report_timestamp=datetime.utcnow(),
                analytics_snapshot=snapshot,
                context_analysis=context_analysis,
                predictions=calibrated_predictions,
                scenarios=scenarios,
                action_plan=action_plan,
                executive_summary=executive_summary,
                key_decisions=[
                    rec.action for rec in recommendations[:5]
                ],
                analysis_confidence=context_analysis.risk_profile.confidence_level,
                limitations=self._identify_limitations(snapshot),
            )

            logger.info(
                f"AI Intelligence Report generated successfully",
                sprint_id=sprint_id,
                risk_level=context_analysis.risk_profile.overall_risk_level,
                predictions_count=len(calibrated_predictions),
                recommendations_count=len(recommendations),
            )

            return report

        except Exception as e:
            logger.error(
                f"Error generating intelligence report: {str(e)}",
                exc_info=True,
            )
            raise

    def learn_from_sprint_outcome(
        self,
        sprint_id: str,
        actual_outcome: Dict[str, Any],
    ) -> None:
        """Learn from actual sprint outcomes to improve future predictions."""

        try:
            logger.info(
                f"Learning from sprint outcome",
                sprint_id=sprint_id,
            )

            # This would typically be called at sprint end
            # Implementation depends on how outcomes are tracked
            # For now, this is a placeholder for future enhancement

            logger.info(
                f"Sprint outcome learning recorded",
                sprint_id=sprint_id,
            )

        except Exception as e:
            logger.error(
                f"Error learning from sprint outcome: {str(e)}",
                exc_info=True,
            )

    def get_model_calibration(
        self,
    ) -> Dict[str, Any]:
        """Get current model calibration data."""

        return self.learner.export_calibration_data()

    def set_model_calibration(
        self,
        calibration_data: Dict[str, Any],
    ) -> None:
        """Import calibration data from previous runs."""

        self.learner.import_calibration_data(calibration_data)

    def _update_snapshot_cache(
        self,
        sprint_id: str,
        snapshot: AnalyticsSnapshot,
    ) -> None:
        """Update snapshot cache."""

        self._snapshot_cache[sprint_id] = snapshot

        if sprint_id not in self._historical_snapshots:
            self._historical_snapshots[sprint_id] = []

        self._historical_snapshots[sprint_id].append(snapshot)

        # Keep only last 10 snapshots per sprint
        if len(self._historical_snapshots[sprint_id]) > 10:
            self._historical_snapshots[sprint_id].pop(0)

    def _get_historical_snapshots(
        self,
        sprint_id: str,
    ) -> List[AnalyticsSnapshot]:
        """Get historical snapshots for trend analysis."""

        return self._historical_snapshots.get(sprint_id, [])

    def _generate_executive_summary(
        self,
        snapshot: AnalyticsSnapshot,
        context_analysis: Any,
        predictions: List[Any],
        scenarios: List[Any],
        recommendations: List[Any],
    ) -> str:
        """Generate executive summary."""

        summary_parts = []

        # Current state
        summary_parts.append(
            f"Sprint Status: {context_analysis.risk_profile.overall_risk_level.value} "
            f"(Risk Score: {context_analysis.risk_profile.risk_score:.0f}/100)"
        )

        summary_parts.append(
            f"Progress: {snapshot.completion_percentage:.1f}% complete "
            f"with {snapshot.days_remaining} days remaining"
        )

        # Key risks
        if context_analysis.risk_profile.primary_risk_factors:
            summary_parts.append(
                f"Primary Risks: {', '.join(context_analysis.risk_profile.primary_risk_factors[:2])}"
            )

        # Predictions
        if predictions:
            completion_pred = next(
                (p for p in predictions if "completion" in p.prediction_type),
                None,
            )
            if completion_pred:
                summary_parts.append(
                    f"Predicted Completion: {completion_pred.prediction_value}% "
                    f"(Confidence: {completion_pred.confidence:.0%})"
                )

        # Recommended actions
        if recommendations:
            summary_parts.append(
                f"Immediate Actions Required: {len([r for r in recommendations if r.priority <= 2])} critical items"
            )

        # Scenarios
        if scenarios:
            nominal = next(
                (s for s in scenarios if "Nominal" in s.scenario_name),
                None,
            )
            if nominal:
                summary_parts.append(
                    f"Expected Outcome: {nominal.expected_outcome.split('.')[0]}"
                )

        return ". ".join(summary_parts) + "."

    def _identify_limitations(
        self,
        snapshot: AnalyticsSnapshot,
    ) -> List[str]:
        """Identify analysis limitations."""

        limitations = []

        if snapshot.total_issues < 5:
            limitations.append(
                "Limited historical data due to small sprint size",
            )

        if snapshot.days_remaining < 1:
            limitations.append(
                "Limited time for corrective actions",
            )

        if snapshot.team_workload_balance == 0:
            limitations.append(
                "Incomplete team workload data",
            )

        limitations.append(
            "Predictions based on available sprint data; "
            "actual outcomes depend on team execution and external factors",
        )

        return limitations
