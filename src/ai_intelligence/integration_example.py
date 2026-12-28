"""Integration example showing how to use the AI Intelligence Layer."""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from src.logger import get_logger
from src.models import Sprint
from src.state_manager import SprintStateManager
from src.ai_intelligence import AIIntelligenceEngine
from src.alerts import AlertEngine
from src.reporting import ReportGenerator

logger = get_logger(__name__)


def integrate_ai_with_existing_system(
    sprint: Sprint,
    state_manager: SprintStateManager,
    historical_velocity: Optional[float] = None,
) -> dict:
    """
    Example integration of AI Intelligence Layer with existing system.

    This shows how to use the AI layer without modifying existing components.

    Args:
        sprint: Current sprint
        state_manager: Existing state manager
        historical_velocity: Optional historical velocity baseline

    Returns:
        Combined analysis including existing components + AI layer insights
    """

    try:
        logger.info(
            f"Integrating AI Intelligence with existing system",
            sprint_id=sprint.id,
        )

        # Step 1: Initialize AI Intelligence Engine (non-invasive)
        ai_engine = AIIntelligenceEngine(
            state_manager=state_manager,
            historical_velocity=historical_velocity,
        )

        # Step 2: Generate comprehensive AI report
        intelligence_report = ai_engine.generate_report(sprint)

        # Step 3: Continue using existing components
        # The existing AlertEngine, ReportGenerator, etc. still work as before
        alert_engine = AlertEngine(state_manager)
        alerts = alert_engine.generate_alerts(sprint)

        # Step 4: Combine results
        combined_output = {
            "timestamp": datetime.utcnow(),
            "sprint_id": sprint.id,
            # AI Intelligence Layer results
            "ai_intelligence": {
                "analytics_snapshot": intelligence_report.analytics_snapshot.model_dump(),
                "risk_profile": intelligence_report.context_analysis.risk_profile.model_dump(),
                "trend_analysis": intelligence_report.context_analysis.trend_analysis.model_dump(),
                "anomalies": intelligence_report.context_analysis.anomaly_report.model_dump(),
                "predictions": [p.model_dump() for p in intelligence_report.predictions],
                "scenarios": [s.model_dump() for s in intelligence_report.scenarios],
                "action_plan": intelligence_report.action_plan.model_dump(),
                "executive_summary": intelligence_report.executive_summary,
                "key_decisions": intelligence_report.key_decisions,
            },
            # Existing system outputs (continue as before)
            "existing_system": {
                "alerts": [a.model_dump() for a in alerts],
                "analysis_confidence": intelligence_report.analysis_confidence,
            },
        }

        logger.info(
            f"Integration complete",
            sprint_id=sprint.id,
            ai_insights=len(intelligence_report.key_decisions),
            alerts=len(alerts),
        )

        return combined_output

    except Exception as e:
        logger.error(
            f"Error in AI integration: {str(e)}",
            exc_info=True,
        )
        raise


def extract_decision_summary(
    intelligence_report,
) -> dict:
    """Extract key decisions from AI report for quick reference."""

    return {
        "risk_level": intelligence_report.context_analysis.risk_profile.overall_risk_level.value,
        "risk_score": intelligence_report.context_analysis.risk_profile.risk_score,
        "immediate_actions": [
            {
                "priority": r.priority,
                "action": r.action,
                "urgency": r.urgency,
            }
            for r in intelligence_report.action_plan.immediate_actions
        ],
        "success_criteria": intelligence_report.action_plan.success_criteria,
        "key_metrics": intelligence_report.action_plan.key_metrics_to_monitor,
    }


def export_intelligence_report(
    intelligence_report,
    output_format: str = "json",
    *,
    format: str | None = None,
) -> str:
    """Export intelligence report in various formats.

    Supports both output_format= and format= for backward compatibility.
    """
    if format is not None:
        output_format = format

    if output_format == "json":
        import json
        return json.dumps(
            intelligence_report.model_dump(),
            default=str,
            indent=2,
        )

    elif output_format == "markdown":
        return _format_as_markdown(intelligence_report)

    elif output_format == "summary":
        return intelligence_report.executive_summary

    else:
        raise ValueError(f"Unknown format: {output_format}")


def _format_as_markdown(
    report,
) -> str:
    """Format intelligence report as markdown."""

    lines = [
        "# AI Intelligence Report",
        f"**Sprint:** {report.sprint_id}",
        f"**Generated:** {report.report_timestamp}",
        f"**Confidence:** {report.analysis_confidence:.0%}",
        "",
        "## Executive Summary",
        report.executive_summary,
        "",
        "## Risk Assessment",
        f"- **Overall Risk:** {report.context_analysis.risk_profile.overall_risk_level.value}",
        f"- **Risk Score:** {report.context_analysis.risk_profile.risk_score:.0f}/100",
        f"- **Primary Factors:** {', '.join(report.context_analysis.risk_profile.primary_risk_factors)}",
        "",
        "## Current Status",
        f"- **Health Score:** {report.analytics_snapshot.health_score}",
        f"- **Completion:** {report.analytics_snapshot.completion_percentage:.1f}%",
        f"- **Blockers:** {report.analytics_snapshot.blocker_count}",
        f"- **Days Remaining:** {report.analytics_snapshot.days_remaining}",
        "",
        "## Predictions",
    ]

    for pred in report.predictions[:3]:
        lines.append(f"- **{pred.prediction_type}:** {pred.prediction_value}")

    lines.extend(
        [
            "",
            "## Scenarios",
        ]
    )

    for scenario in report.scenarios:
        lines.append(
            f"- **{scenario.scenario_name}** ({scenario.probability:.0%}): "
            f"{scenario.expected_outcome}"
        )

    lines.extend(
        [
            "",
            "## Immediate Actions",
        ]
    )

    for action in report.action_plan.immediate_actions[:5]:
        lines.append(f"1. **{action.action}** - {action.rationale}")

    return "\n".join(lines)
