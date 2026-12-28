"""Contextual Reasoning Engine - Pattern recognition and multi-dimensional analysis."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional

from src.logger import get_logger
from src.state_manager import SprintStateManager
from src.ai_intelligence.models import (
    AnalyticsSnapshot,
    AnomalyReport,
    AnomalyType,
    ContextAnalysis,
    RiskLevel,
    RiskProfile,
    TrendAnalysis,
    TrendDirection,
)

logger = get_logger(__name__)


class ContextualReasoningEngine:
    """Performs multi-dimensional pattern recognition and contextual analysis."""

    def __init__(
        self,
        state_manager: Optional[SprintStateManager] = None,
    ):
        """Initialize reasoning engine."""
        self.state_manager = state_manager

    def analyze(
        self,
        snapshot: AnalyticsSnapshot,
        historical_snapshots: Optional[List[AnalyticsSnapshot]] = None,
    ) -> ContextAnalysis:
        """Perform comprehensive contextual analysis."""
        try:
            logger.info(
                f"Starting contextual analysis for sprint {snapshot.sprint_id}",
            )

            risk_profile = self._synthesize_risk(snapshot)
            trend_analysis = self._analyze_trends(
                snapshot,
                historical_snapshots or [],
            )
            anomaly_report = self._detect_anomalies(
                snapshot,
                historical_snapshots or [],
            )

            narrative = self._generate_narrative(
                snapshot,
                risk_profile,
                trend_analysis,
                anomaly_report,
            )

            key_insights = self._extract_key_insights(
                risk_profile,
                trend_analysis,
                anomaly_report,
            )

            patterns = self._identify_patterns(
                snapshot,
                risk_profile,
                trend_analysis,
            )

            analysis = ContextAnalysis(
                sprint_id=snapshot.sprint_id,
                analysis_timestamp=datetime.utcnow(),
                risk_profile=risk_profile,
                trend_analysis=trend_analysis,
                anomaly_report=anomaly_report,
                narrative=narrative,
                key_insights=key_insights,
                patterns_identified=patterns,
            )

            logger.info(
                f"Contextual analysis complete",
                risk_level=risk_profile.overall_risk_level,
                anomalies_detected=anomaly_report.anomaly_count,
            )

            return analysis

        except Exception as e:
            logger.error(
                f"Error in contextual analysis: {str(e)}",
                exc_info=True,
            )
            raise

    def _synthesize_risk(
        self,
        snapshot: AnalyticsSnapshot,
    ) -> RiskProfile:
        """Synthesize overall risk from multiple signals."""

        # Component risk scores (0-100)
        completion_risk_score = self._calculate_completion_risk(snapshot)
        blocker_risk_score = self._calculate_blocker_risk(snapshot)
        velocity_risk_score = self._calculate_velocity_risk(snapshot)
        capacity_risk_score = self._calculate_capacity_risk(snapshot)
        execution_risk_score = self._calculate_execution_risk(snapshot)

        # Weighted overall risk (with different weights per factor)
        overall_score = (
            completion_risk_score * 0.35
            + blocker_risk_score * 0.25
            + velocity_risk_score * 0.20
            + capacity_risk_score * 0.15
            + execution_risk_score * 0.05
        )

        # Classify risk level
        if overall_score >= 75:
            risk_level = RiskLevel.CRITICAL
        elif overall_score >= 55:
            risk_level = RiskLevel.HIGH
        elif overall_score >= 35:
            risk_level = RiskLevel.MEDIUM
        elif overall_score >= 15:
            risk_level = RiskLevel.LOW
        else:
            risk_level = RiskLevel.MINIMAL

        # Identify primary risk factors
        primary_factors = self._identify_primary_risks(
            completion_risk_score,
            blocker_risk_score,
            velocity_risk_score,
            capacity_risk_score,
            execution_risk_score,
        )

        profile = RiskProfile(
            sprint_id=snapshot.sprint_id,
            analysis_timestamp=datetime.utcnow(),
            overall_risk_level=risk_level,
            risk_score=round(overall_score, 2),
            completion_risk={
                "score": completion_risk_score,
                "probability": snapshot.predicted_completion_probability,
                "remaining_work_percentage": (
                    100 - snapshot.completion_percentage
                ),
            },
            blocker_risk={
                "score": blocker_risk_score,
                "active_blockers": snapshot.blocker_count,
                "stagnant_issues": snapshot.stagnant_count,
            },
            velocity_risk={
                "score": velocity_risk_score,
                "trend": snapshot.velocity_trend,
                "current_pace": snapshot.completion_percentage,
            },
            team_capacity_risk={
                "score": capacity_risk_score,
                "workload_balance": snapshot.team_workload_balance,
                "days_remaining": snapshot.days_remaining,
            },
            execution_risk={
                "score": execution_risk_score,
                "health_score": snapshot.health_score,
                "classification": snapshot.health_classification,
            },
            primary_risk_factors=primary_factors[:3],
            contributing_factors=primary_factors[3:],
            confidence_level=self._calculate_confidence(snapshot),
        )

        return profile

    def _analyze_trends(
        self,
        current: AnalyticsSnapshot,
        historical: List[AnalyticsSnapshot],
    ) -> TrendAnalysis:
        """Analyze trends across multiple dimensions."""

        if not historical:
            # No history - assume stable
            return TrendAnalysis(
                sprint_id=current.sprint_id,
                analysis_timestamp=datetime.utcnow(),
                velocity_trend=TrendDirection.STABLE,
                velocity_velocity_change=0.0,
                blocker_trend=TrendDirection.STABLE,
                blocker_change_count=0,
                completion_trend=TrendDirection.STABLE,
                completion_pace_change=0.0,
                team_workload_trend=TrendDirection.STABLE,
                workload_change_percentage=0.0,
                overall_momentum=TrendDirection.STABLE,
                sprints_analyzed=1,
                analysis_period_days=0,
            )

        # Velocity trend
        recent_velocities = [
            snap.velocity_trend for snap in historical[-5:]
        ]
        velocity_trend = self._determine_trend(recent_velocities)
        velocity_change = (
            current.velocity_trend - recent_velocities[0]
            if recent_velocities
            else 0
        )

        # Blocker trend
        recent_blockers = [
            snap.blocker_count for snap in historical[-5:]
        ]
        blocker_trend = self._determine_trend(
            [-b for b in recent_blockers],  # Invert - fewer is better
        )
        blocker_change = (
            current.blocker_count - recent_blockers[0]
            if recent_blockers
            else 0
        )

        # Completion trend
        recent_completions = [
            snap.completion_percentage for snap in historical[-5:]
        ]
        completion_trend = self._determine_trend(recent_completions)
        completion_change = (
            current.completion_percentage - recent_completions[0]
            if recent_completions
            else 0
        )

        # Workload trend
        recent_workloads = [
            snap.team_workload_balance for snap in historical[-5:]
        ]
        workload_trend = self._determine_trend(
            recent_workloads,
        )
        workload_change = (
            (
                (current.team_workload_balance - recent_workloads[0])
                / recent_workloads[0]
            )
            * 100
            if recent_workloads and recent_workloads[0] > 0
            else 0
        )

        # Overall momentum (weighted)
        trend_values = {
            "velocity": velocity_trend.value,
            "blockers": blocker_trend.value,
            "completion": completion_trend.value,
            "workload": workload_trend.value,
        }

        # Count improving vs degrading
        improving = sum(
            1 for v in trend_values.values()
            if v == TrendDirection.IMPROVING.value
        )
        degrading = sum(
            1 for v in trend_values.values()
            if v == TrendDirection.DEGRADING.value
        )

        if improving > degrading:
            momentum = TrendDirection.IMPROVING
        elif degrading > improving:
            momentum = TrendDirection.DEGRADING
        else:
            momentum = TrendDirection.STABLE

        return TrendAnalysis(
            sprint_id=current.sprint_id,
            analysis_timestamp=datetime.utcnow(),
            velocity_trend=velocity_trend,
            velocity_velocity_change=round(velocity_change, 2),
            blocker_trend=blocker_trend,
            blocker_change_count=int(blocker_change),
            completion_trend=completion_trend,
            completion_pace_change=round(completion_change, 2),
            team_workload_trend=workload_trend,
            workload_change_percentage=round(workload_change, 2),
            overall_momentum=momentum,
            sprints_analyzed=len(historical) + 1,
            analysis_period_days=len(historical),
        )

    def _detect_anomalies(
        self,
        current: AnalyticsSnapshot,
        historical: List[AnalyticsSnapshot],
    ) -> AnomalyReport:
        """Detect anomalies and unusual patterns."""

        anomalies: List[Dict[str, Any]] = []
        deviations = {}

        if historical:
            avg_health = sum(s.health_score for s in historical) / len(
                historical,
            )
            health_dev = current.health_score - avg_health
            if abs(health_dev) > 25:
                anomalies.append(
                    {
                        "type": AnomalyType.UNUSUAL_VELOCITY.value,
                        "description": (
                            f"Health score deviation: "
                            f"{health_dev:+.1f} points"
                        ),
                        "severity": (
                            "HIGH" if abs(health_dev) > 40 else "MEDIUM"
                        ),
                    }
                )
                deviations["health_score"] = round(health_dev, 2)

            avg_blockers = sum(s.blocker_count for s in historical) / len(
                historical,
            )
            blocker_dev = current.blocker_count - avg_blockers
            if blocker_dev > avg_blockers * 0.5:
                anomalies.append(
                    {
                        "type": AnomalyType.UNEXPECTED_BLOCKERS.value,
                        "description": (
                            f"Blocker spike: {current.blocker_count} "
                            f"(average: {avg_blockers:.1f})"
                        ),
                        "severity": (
                            "HIGH"
                            if blocker_dev > avg_blockers * 1.5
                            else "MEDIUM"
                        ),
                    }
                )
                deviations["blocker_count"] = round(blocker_dev, 2)

            avg_workload = sum(
                s.team_workload_balance for s in historical
            ) / len(historical)
            workload_dev = current.team_workload_balance - avg_workload
            if abs(workload_dev) > 0.2:
                anomalies.append(
                    {
                        "type": AnomalyType.TEAM_OVERLOAD.value,
                        "description": (
                            f"Workload imbalance: "
                            f"{current.team_workload_balance:.2f} "
                            f"(average: {avg_workload:.2f})"
                        ),
                        "severity": (
                            "HIGH" if abs(workload_dev) > 0.35 else "MEDIUM"
                        ),
                    }
                )
                deviations["workload_balance"] = round(workload_dev, 3)

        # Check for stagnation pattern
        if (
            current.stagnant_count > 0
            and current.stagnant_count > current.blocker_count
        ):
            anomalies.append(
                {
                    "type": AnomalyType.STAGNATION.value,
                    "description": (
                        f"High stagnation detected: "
                        f"{current.stagnant_count} stagnant issues"
                    ),
                    "severity": (
                        "CRITICAL"
                        if current.stagnant_count > 5
                        else "HIGH"
                    ),
                }
            )

        # Check for scope creep
        if current.total_issues > 20 and 0 < current.days_remaining < 3:
            completion_needed = (
                (100 - current.completion_percentage) / current.days_remaining
            )
            if completion_needed > 35:
                anomalies.append(
                    {
                        "type": AnomalyType.SCOPE_CREEP.value,
                        "description": (
                            f"Potential scope creep: "
                            f"Need {completion_needed:.1f}% "
                            f"completion per day"
                        ),
                        "severity": "HIGH",
                    }
                )

        confidence = (
            0.9 if len(historical) >= 5 else 0.7 if historical else 0.5
        )

        return AnomalyReport(
            sprint_id=current.sprint_id,
            analysis_timestamp=datetime.utcnow(),
            anomalies_detected=anomalies,
            anomaly_count=len(anomalies),
            unusual_patterns=[a["description"] for a in anomalies],
            deviation_from_baseline=deviations,
            confidence_scores={
                "overall": confidence,
                "blocker_detection": 0.85,
                "trend_analysis": 0.8 if historical else 0.5,
            },
            severity_distribution={
                "CRITICAL": sum(
                    1 for a in anomalies if a.get("severity") == "CRITICAL"
                ),
                "HIGH": sum(
                    1 for a in anomalies if a.get("severity") == "HIGH"
                ),
                "MEDIUM": sum(
                    1 for a in anomalies if a.get("severity") == "MEDIUM"
                ),
            },
        )

    def _calculate_completion_risk(
        self,
        snapshot: AnalyticsSnapshot,
    ) -> float:
        """Calculate completion risk score (0-100)."""
        # Lower completion % = higher risk
        risk = 100 - snapshot.predicted_completion_probability
        # Factor in days remaining
        if snapshot.days_remaining < 2 and snapshot.completion_percentage < 80:
            risk += 20
        return min(100, max(0, risk))

    def _calculate_blocker_risk(
        self,
        snapshot: AnalyticsSnapshot,
    ) -> float:
        """Calculate blocker risk score (0-100)."""
        risk = min(100, snapshot.blocker_count * 15)
        risk += min(30, snapshot.stagnant_count * 10)
        return min(100, max(0, risk))

    def _calculate_velocity_risk(
        self,
        snapshot: AnalyticsSnapshot,
    ) -> float:
        """Calculate velocity risk score (0-100)."""
        # Negative trend = higher risk
        risk = 0.0
        if snapshot.velocity_trend < -10:
            risk = 70
        elif snapshot.velocity_trend < 0:
            risk = 40
        elif snapshot.velocity_trend > 20:
            risk = 5
        else:
            risk = 20
        return min(100, max(0, risk))

    def _calculate_capacity_risk(
        self,
        snapshot: AnalyticsSnapshot,
    ) -> float:
        """Calculate team capacity risk score (0-100)."""
        # Workload imbalance = higher risk
        risk = 0.0
        if snapshot.team_workload_balance < 0.5:
            risk = 80
        elif snapshot.team_workload_balance < 0.7:
            risk = 50
        else:
            risk = 20
        return min(100, max(0, risk))

    def _calculate_execution_risk(
        self,
        snapshot: AnalyticsSnapshot,
    ) -> float:
        """Calculate execution risk score (0-100)."""
        # Health score already reflects execution
        if snapshot.health_classification == "Red":
            return 90.0
        elif snapshot.health_classification == "Yellow":
            return 60.0
        else:
            return 30.0

    def _identify_primary_risks(
        self,
        *risk_scores: float,
    ) -> List[str]:
        """Identify primary risk factors ranked by score."""
        risks = [
            ("Completion Risk", risk_scores[0]),
            ("Blocker Risk", risk_scores[1]),
            ("Velocity Risk", risk_scores[2]),
            ("Capacity Risk", risk_scores[3]),
            ("Execution Risk", risk_scores[4]),
        ]
        # Sort by score descending
        risks.sort(key=lambda x: x[1], reverse=True)
        return [r[0] for r in risks if r[1] > 30]

    def _determine_trend(
        self,
        values: List[float],
    ) -> TrendDirection:
        """Determine trend from historical values."""
        if not values or len(values) < 3:
            return TrendDirection.STABLE

        recent_values = values[-2:]
        older_values = values[:-2]

        recent_avg = sum(recent_values) / len(recent_values)
        older_avg = sum(older_values) / len(older_values)

        change_pct = (
            (recent_avg - older_avg) / abs(older_avg or 1) * 100
        )

        if change_pct > 5:
            return TrendDirection.IMPROVING
        elif change_pct < -5:
            return TrendDirection.DEGRADING

        return TrendDirection.STABLE

    def _calculate_confidence(
        self,
        snapshot: AnalyticsSnapshot,
    ) -> float:
        """Calculate overall confidence in analysis."""
        confidence = 0.5

        if snapshot.total_issues > 15:
            confidence += 0.15
        if snapshot.blocker_count >= 0:
            confidence += 0.15
        if snapshot.days_remaining > 2:
            confidence += 0.15

        return min(0.95, max(0.5, confidence))

    def _generate_narrative(
        self,
        snapshot: AnalyticsSnapshot,
        risk_profile: RiskProfile,
        trend_analysis: TrendAnalysis,
        anomaly_report: AnomalyReport,
    ) -> str:
        """Generate a human-readable sprint analysis narrative."""
        risk_level = risk_profile.overall_risk_level.value
        momentum = trend_analysis.overall_momentum.value

        narrative_parts = [
            (
                f"Sprint {snapshot.sprint_id} currently has "
                f"{risk_level.lower()} overall risk "
                f"(risk score: {risk_profile.risk_score:.1f}/100)."
            ),
            (
                f"Completion stands at "
                f"{snapshot.completion_percentage:.1f}%, "
                f"with {snapshot.blocker_count} active blockers "
                f"and {snapshot.stagnant_count} stagnant issues."
            ),
            (
                f"Overall sprint momentum is {momentum.lower()}, "
                f"with {snapshot.days_remaining} days remaining."
            ),
        ]

        if anomaly_report.anomaly_count > 0:
            narrative_parts.append(
                f"The analysis detected {anomaly_report.anomaly_count} "
                "anomalies: "
                + "; ".join(anomaly_report.unusual_patterns[:3])
                + "."
            )
        else:
            narrative_parts.append(
                "No significant anomalies were detected."
            )

        if risk_profile.primary_risk_factors:
            narrative_parts.append(
                "The main risk factors are "
                + ", ".join(risk_profile.primary_risk_factors[:3])
                + "."
            )

        return " ".join(narrative_parts)

    def _extract_key_insights(
        self,
        risk_profile: RiskProfile,
        trend_analysis: TrendAnalysis,
        anomaly_report: AnomalyReport,
    ) -> List[str]:
        """Extract key insights for executive summary."""
        insights = []

        insights.append(
            f"Overall Risk Level: {risk_profile.overall_risk_level.value} "
            f"(Score: {risk_profile.risk_score:.0f}/100)"
        )

        insights.append(
            f"Sprint Momentum: {trend_analysis.overall_momentum.value}"
        )

        if anomaly_report.anomaly_count > 0:
            insights.append(
                f"Anomalies Detected: {anomaly_report.anomaly_count} "
                "unusual patterns"
            )

        if risk_profile.primary_risk_factors:
            insights.append(
                "Primary Risks: "
                + ", ".join(risk_profile.primary_risk_factors[:2])
            )

        return insights[:5]

    def _identify_patterns(
        self,
        snapshot: AnalyticsSnapshot,
        risk_profile: RiskProfile,
        trend_analysis: TrendAnalysis,
    ) -> List[str]:
        """Identify recurring patterns."""
        patterns = []

        if (
            trend_analysis.blocker_trend == TrendDirection.DEGRADING
            and risk_profile.risk_score > 60
        ):
            patterns.append("Increasing blocker accumulation pattern")

        if (
            trend_analysis.velocity_trend == TrendDirection.DEGRADING
            and snapshot.days_remaining < 3
        ):
            patterns.append("Late-sprint slowdown pattern")

        if (
            snapshot.team_workload_balance < 0.6
            and snapshot.total_issues > 15
        ):
            patterns.append("Unbalanced workload distribution")

        if (
            snapshot.completion_percentage < 50
            and snapshot.days_remaining <= 3
        ):
            patterns.append("Behind-schedule delivery pattern")

        return patterns
