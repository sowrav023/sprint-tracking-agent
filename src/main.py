"""Production-style Sprint Tracking Agent entrypoint."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List

from src.logger import get_logger
from src.models import (
    Alert,
    AlertSeverity,
    AlertType,
    DailySummary,
    Retrospective,
)

logger = get_logger(__name__)


class MockJiraService:
    """Mock Jira service for demo purposes."""

    def get_active_sprint(self) -> Dict[str, Any]:
        return {
            "sprint_id": "SPRINT-24",
            "board_id": "BOARD-1",
            "sprint_name": "Payments Sprint 24",
        }

    def get_sprint_issues(self) -> List[Dict[str, Any]]:
        return [
            {
                "key": "PAY-101",
                "status": "Done",
                "story_points": 5,
                "assignee": "Alice",
            },
            {
                "key": "PAY-102",
                "status": "In Progress",
                "story_points": 8,
                "assignee": "Bob",
            },
            {
                "key": "PAY-103",
                "status": "Blocked",
                "story_points": 3,
                "assignee": "Charlie",
            },
            {
                "key": "PAY-104",
                "status": "Stale",
                "story_points": 2,
                "assignee": "David",
            },
        ]


class SprintAnalyzer:
    """Sprint analysis engine."""

    def generate_summary(
        self,
        sprint_data: Dict[str, Any],
        issues: List[Dict[str, Any]],
    ) -> DailySummary:
        """Generate sprint health summary."""

        completed = [
            issue["key"]
            for issue in issues
            if issue["status"] == "Done"
        ]

        in_progress = [
            issue["key"]
            for issue in issues
            if issue["status"] == "In Progress"
        ]

        blockers = [
            issue["key"]
            for issue in issues
            if issue["status"] == "Blocked"
        ]

        stale_issues = [
            issue["key"]
            for issue in issues
            if issue["status"] == "Stale"
        ]

        total_issues = len(issues)

        # ------------------------------------------------------------------
        # STORY POINT BASED COMPLETION
        # ------------------------------------------------------------------

        planned_story_points = sum(
            issue["story_points"]
            for issue in issues
        )

        completed_story_points = sum(
            issue["story_points"]
            for issue in issues
            if issue["status"] == "Done"
        )

        completion_percentage = (
            (
                completed_story_points
                / planned_story_points
            ) * 100
            if planned_story_points > 0
            else 0
        )

        # ------------------------------------------------------------------
        # HEALTH SCORE CALCULATION
        # ------------------------------------------------------------------

        # Completion contribution (0–40)
        completion_score = (
            completion_percentage * 0.4
        )

        # Blocker penalties
        blocker_penalty = (
            len(blockers) * 20
        )

        # Stale issue penalties
        stale_penalty = (
            len(stale_issues) * 10
        )

        # Spillover / unfinished work penalty
        unfinished_ratio = (
            (
                total_issues
                - len(completed)
            ) / total_issues
            if total_issues > 0
            else 0
        )

        spillover_penalty = (
            unfinished_ratio * 20
        )

        # Base score
        base_score = 40

        # Final health score
        health_score = int(
            completion_score
            + base_score
            - blocker_penalty
            - stale_penalty
            - spillover_penalty
        )

        # Clamp score between 0 and 100
        health_score = max(
            0,
            min(100, health_score),
        )

        # ------------------------------------------------------------------
        # HEALTH CLASSIFICATION
        # ------------------------------------------------------------------

        if health_score >= 85:
            health_classification = "Healthy"

        elif health_score >= 70:
            health_classification = "Stable"

        elif health_score >= 50:
            health_classification = "At Risk"

        else:
            health_classification = "Critical"

        # ------------------------------------------------------------------
        # COMPLETION PROBABILITY
        # ------------------------------------------------------------------

        completion_probability = max(
            0,
            min(
                100,
                int(
                    completion_percentage
                    - blocker_penalty * 0.5
                    - stale_penalty * 0.3
                ),
            ),
        )

        # ------------------------------------------------------------------
        # SPILLOVER RISK
        # ------------------------------------------------------------------

        if unfinished_ratio >= 0.7:
            spillover_risk = "High"

        elif unfinished_ratio >= 0.4:
            spillover_risk = "Medium"

        else:
            spillover_risk = "Low"

        # ------------------------------------------------------------------
        # RECOMMENDED FOCUS
        # ------------------------------------------------------------------

        recommended_focus: List[str] = []

        if blockers:
            recommended_focus.append(
                "Resolve blockers immediately"
            )

        if stale_issues:
            recommended_focus.append(
                "Reduce stale issues"
            )

        if completion_percentage < 50:
            recommended_focus.append(
                "Increase completed throughput"
            )

        if len(in_progress) > len(completed):
            recommended_focus.append(
                "Reduce work in progress"
            )

        if not recommended_focus:
            recommended_focus.append(
                "Maintain sprint execution pace"
            )

        return DailySummary(
            sprint_id=sprint_data["sprint_id"],
            board_id=sprint_data["board_id"],
            sprint_name=sprint_data["sprint_name"],
            generated_at=datetime.utcnow(),
            health_score=health_score,
            health_classification=health_classification,
            completion_percentage=completion_percentage,
            completed_today=completed,
            in_progress=in_progress,
            blockers=blockers,
            stale_issues=stale_issues,
            overloaded_engineers=[],
            top_risks=blockers + stale_issues,
            at_risk_issues=blockers + stale_issues,
            recommended_focus=recommended_focus,
            completion_probability=completion_probability,
            spillover_risk=spillover_risk,
            jira_board_url="https://jira.example.com/board/1",
            metrics={
                "total_issues": total_issues,
                "completed_issues": len(completed),
                "planned_story_points": planned_story_points,
                "completed_story_points": completed_story_points,
                "unfinished_ratio": round(
                    unfinished_ratio,
                    2,
                ),
            },
        )

    def generate_alerts(
        self,
        sprint_data: Dict[str, Any],
        issues: List[Dict[str, Any]],
    ) -> List[Alert]:
        """Generate sprint alerts."""

        alerts: List[Alert] = []

        for issue in issues:

            if issue["status"] == "Blocked":

                alerts.append(
                    Alert(
                        alert_id=f"ALERT-{issue['key']}",
                        sprint_id=sprint_data["sprint_id"],
                        board_id=sprint_data["board_id"],
                        alert_type=AlertType.BLOCKED_ISSUE,
                        severity=AlertSeverity.HIGH,
                        timestamp=datetime.utcnow(),
                        issue_key=issue["key"],
                        message=f"Issue {issue['key']} is blocked",
                        recommended_action=(
                            "Resolve blocker immediately"
                        ),
                        affected_issues=[
                            issue["key"]
                        ],
                    )
                )

        return alerts

    def generate_retrospective(
        self,
        sprint_data: Dict[str, Any],
        issues: List[Dict[str, Any]],
    ) -> Retrospective:
        """Generate retrospective."""

        planned_story_points = sum(
            issue["story_points"]
            for issue in issues
        )

        delivered_story_points = sum(
            issue["story_points"]
            for issue in issues
            if issue["status"] == "Done"
        )

        completion_rate = (
            (
                delivered_story_points
                / planned_story_points
            ) * 100
            if planned_story_points > 0
            else 0
        )

        spillover_issues = [
            issue["key"]
            for issue in issues
            if issue["status"] != "Done"
        ]

        return Retrospective(
            sprint_id=sprint_data["sprint_id"],
            board_id=sprint_data["board_id"],
            sprint_name=sprint_data["sprint_name"],
            generated_at=datetime.utcnow(),
            planned_story_points=planned_story_points,
            delivered_story_points=delivered_story_points,
            completion_rate=completion_rate,
            velocity=delivered_story_points,
            spillover_issues=spillover_issues,
            spillover_story_points=(
                planned_story_points
                - delivered_story_points
            ),
            bottleneck_issues=[
                issue["key"]
                for issue in issues
                if issue["status"] == "Blocked"
            ],
            common_blockers=[
                "API dependency",
                "Environment instability",
            ],
            team_execution_trends={},
            action_items=[
                "Improve estimation",
                "Reduce WIP",
                "Resolve blockers earlier",
            ],
            comparison_to_previous={},
        )


def generate_ai_explanation(
    summary: DailySummary,
) -> str:
    """Generate AI-style sprint explanation."""

    explanation = []

    explanation.append(
        f"The sprint '{summary.sprint_name}' "
        f"is currently classified as "
        f"'{summary.health_classification}'."
    )

    explanation.append(
        f"Current sprint health score is "
        f"{summary.health_score}/100 with "
        f"{summary.completion_percentage:.2f}% "
        f"story point completion."
    )

    if summary.blockers:

        explanation.append(
            "Critical blockers are impacting "
            "overall sprint throughput."
        )

    if summary.stale_issues:

        explanation.append(
            "Stale issues indicate delayed "
            "execution and increased spillover risk."
        )

    if summary.completion_percentage < 50:

        explanation.append(
            "Current delivery velocity is "
            "below expected sprint pace."
        )

    if summary.spillover_risk == "High":

        explanation.append(
            "There is a high probability "
            "of sprint spillover."
        )

    explanation.append(
        "Recommended focus should be on "
        "resolving blockers, reducing WIP, "
        "and improving delivery throughput."
    )

    return " ".join(explanation)


def print_summary(
    summary: DailySummary,
) -> None:
    """Print sprint summary."""

    print("\n" + "=" * 80)
    print("🚀 SPRINT HEALTH SUMMARY")
    print("=" * 80)

    print(
        f"\nSprint Name        : "
        f"{summary.sprint_name}"
    )

    print(
        f"Health Status      : "
        f"{summary.health_classification}"
    )

    print(
        f"Health Score       : "
        f"{summary.health_score}/100"
    )

    print(
        f"Completion         : "
        f"{summary.completion_percentage:.2f}%"
    )

    print(
        f"Completion Chance  : "
        f"{summary.completion_probability}%"
    )

    print(
        f"Spillover Risk     : "
        f"{summary.spillover_risk}"
    )

    print("\n✅ Completed Issues")

    for issue in summary.completed_today:
        print(f"   • {issue}")

    print("\n🔄 In Progress")

    for issue in summary.in_progress:
        print(f"   • {issue}")

    print("\n🚨 Blockers")

    for issue in summary.blockers:
        print(f"   • {issue}")

    print("\n⚠️ Stale Issues")

    for issue in summary.stale_issues:
        print(f"   • {issue}")

    print("\n📌 Recommended Focus")

    for item in summary.recommended_focus:
        print(f"   • {item}")


def print_alerts(
    alerts: List[Alert],
) -> None:
    """Print alerts."""

    print("\n" + "=" * 80)
    print("🚨 ACTIVE ALERTS")
    print("=" * 80)

    if not alerts:
        print("\nNo active alerts")
        return

    for alert in alerts:

        print(
            f"\nIssue              : "
            f"{alert.issue_key}"
        )

        print(
            f"Severity           : "
            f"{alert.severity.value}"
        )

        print(
            f"Message            : "
            f"{alert.message}"
        )

        print(
            f"Recommended Action : "
            f"{alert.recommended_action}"
        )


def print_retrospective(
    retrospective: Retrospective,
) -> None:
    """Print retrospective."""

    print("\n" + "=" * 80)
    print("📊 SPRINT RETROSPECTIVE")
    print("=" * 80)

    print(
        f"\nVelocity            : "
        f"{retrospective.velocity}"
    )

    print(
        f"Completion Rate     : "
        f"{retrospective.completion_rate:.2f}%"
    )

    print(
        f"Planned SP          : "
        f"{retrospective.planned_story_points}"
    )

    print(
        f"Delivered SP        : "
        f"{retrospective.delivered_story_points}"
    )

    print("\n📉 Spillover Issues")

    for issue in retrospective.spillover_issues:
        print(f"   • {issue}")

    print("\n🚧 Bottlenecks")

    for issue in retrospective.bottleneck_issues:
        print(f"   • {issue}")

    print("\n📌 Action Items")

    for item in retrospective.action_items:
        print(f"   • {item}")


def print_ai_explanation(
    explanation: str,
) -> None:
    """Print AI sprint explanation."""

    print("\n" + "=" * 80)
    print("🤖 AI SPRINT INSIGHT")
    print("=" * 80)

    print(f"\n{explanation}")


def main() -> None:
    """Main application workflow."""

    logger.info(
        "Starting Sprint Tracking Agent"
    )

    print("\n" + "=" * 80)
    print("🚀 AI-POWERED SPRINT TRACKING AGENT")
    print("=" * 80)

    jira_service = MockJiraService()

    analyzer = SprintAnalyzer()

    sprint_data = (
        jira_service.get_active_sprint()
    )

    issues = (
        jira_service.get_sprint_issues()
    )

    logger.info(
        "Collected sprint data",
        sprint=sprint_data["sprint_name"],
        issues=len(issues),
    )

    summary = analyzer.generate_summary(
        sprint_data=sprint_data,
        issues=issues,
    )

    alerts = analyzer.generate_alerts(
        sprint_data=sprint_data,
        issues=issues,
    )

    retrospective = (
        analyzer.generate_retrospective(
            sprint_data=sprint_data,
            issues=issues,
        )
    )

    ai_explanation = (
        generate_ai_explanation(summary)
    )

    print_summary(summary)

    print_alerts(alerts)

    print_retrospective(retrospective)

    print_ai_explanation(ai_explanation)

    print("\n" + "=" * 80)

    print(
        "✅ Agent execution completed successfully"
    )

    print("=" * 80 + "\n")


if __name__ == "__main__":
    main()