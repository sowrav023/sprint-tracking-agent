
"""Microsoft Teams Adaptive Card message builder."""

from datetime import datetime
from typing import List, Optional

from src.models import (
    Alert,
    AlertSeverity,
    DailySummary,
    Retrospective,
    Sprint,
    SprintHealth,
)


class TeamsMessageBuilder:
    """Build Adaptive Cards for Microsoft Teams notifications."""

    CARD_VERSION = "1.4"
    MAX_DISPLAY_ITEMS = 10

    @staticmethod
    def _value(value) -> str:
        """Convert enums and other values to display text."""
        return str(getattr(value, "value", value))

    @staticmethod
    def _timestamp(value: Optional[datetime]) -> str:
        """Format a datetime for display."""
        if value is None:
            return "Not available"
        return value.strftime("%d %b %Y, %I:%M %p UTC")

    @staticmethod
    def _text(
        text: str,
        weight: str = "Default",
        size: str = "Default",
        color: str = "Default",
        wrap: bool = True,
    ) -> dict:
        """Create an Adaptive Card TextBlock."""
        return {
            "type": "TextBlock",
            "text": str(text),
            "weight": weight,
            "size": size,
            "color": color,
            "wrap": wrap,
        }

    @staticmethod
    def _facts(items: dict) -> dict:
        """Create an Adaptive Card FactSet."""
        return {
            "type": "FactSet",
            "facts": [
                {
                    "title": str(key),
                    "value": str(value),
                }
                for key, value in items.items()
            ],
        }

    @classmethod
    def _list_section(
        cls,
        title: str,
        items: List[str],
        color: str = "Default",
    ) -> List[dict]:
        """Build a section containing a list of items."""
        result = [cls._text(title, weight="Bolder")]

        if not items:
            result.append(cls._text("None"))
            return result

        for item in items[:cls.MAX_DISPLAY_ITEMS]:
            result.append(
                cls._text(f"• {item}", color=color)
            )

        remaining = len(items) - cls.MAX_DISPLAY_ITEMS

        if remaining > 0:
            result.append(
                cls._text(f"+ {remaining} more item(s)")
            )

        return result

    @staticmethod
    def _card(body: List[dict], actions: Optional[List[dict]] = None) -> dict:
        """Create the common Adaptive Card structure."""
        card = {
            "$schema": "http://adaptivecards.io/schemas/adaptive-card.json",
            "type": "AdaptiveCard",
            "version": TeamsMessageBuilder.CARD_VERSION,
            "body": body,
        }

        if actions:
            card["actions"] = actions

        return card

    @classmethod
    def build_sprint_health_card(
        cls,
        sprint: Sprint,
        health: SprintHealth,
        alerts: Optional[List[Alert]] = None,
    ) -> dict:
        """Build a sprint health summary card."""

        classification = cls._value(health.classification)
        color_map = {
            "green": "Good",
            "yellow": "Warning",
            "red": "Attention",
        }
        health_color = color_map.get(
            classification.lower(),
            "Default",
        )

        body = [
            cls._text(
                f"Sprint Health: {sprint.name}",
                weight="Bolder",
                size="Large",
            ),
            cls._text(
                f"Health: {classification}",
                weight="Bolder",
                color=health_color,
            ),
            cls._facts({
                "Sprint ID": sprint.id,
                "Board ID": sprint.board_id,
                "State": cls._value(sprint.state),
                "Health score": f"{health.health_score}/100",
                "Completion": f"{health.completion_percentage:.1f}%",
                "Completion probability": (
                    f"{health.completion_probability:.1f}%"
                ),
                "Days remaining": sprint.days_remaining(),
                "Story points": sprint.total_story_points(),
                "Delivered points": sprint.completed_story_points(),
            }),
            cls._text("Risk indicators", weight="Bolder", size="Medium"),
            cls._facts({
                "Blocked issues": health.blocked_issues_count,
                "Stagnant issues": health.stagnant_issues_count,
                "Overdue issues": health.overdue_issues_count,
                "Unassigned issues": health.unassigned_issues_count,
                "Spillover risk": health.spillover_risk,
            }),
        ]

        if sprint.goal:
            body.extend([
                cls._text("Sprint goal", weight="Bolder"),
                cls._text(sprint.goal),
            ])

        if alerts:
            body.append(
                cls._text(
                    f"Active alerts: {len(alerts)}",
                    weight="Bolder",
                    color="Attention",
                )
            )

        return cls._card(body)

    @classmethod
    def build_alert_card(cls, alert: Alert) -> dict:
        """Build a card for an individual alert."""

        severity = cls._value(alert.severity)

        severity_colors = {
            "Critical": "Attention",
            "High": "Warning",
            "Medium": "Warning",
            "Low": "Good",
        }

        body = [
            cls._text(
                "Sprint Alert",
                weight="Bolder",
                size="Large",
            ),
            cls._text(
                severity.upper(),
                weight="Bolder",
                color=severity_colors.get(severity, "Default"),
            ),
            cls._facts({
                "Alert ID": alert.alert_id,
                "Type": cls._value(alert.alert_type),
                "Sprint": alert.sprint_id,
                "Board": alert.board_id,
                "Issue": alert.issue_key or "N/A",
                "Owner": alert.owner or "Unassigned",
                "Time": cls._timestamp(alert.timestamp),
                "Status": "Resolved" if alert.resolved else "Active",
            }),
            cls._text("Alert details", weight="Bolder"),
            cls._text(alert.message),
            cls._text("Recommended action", weight="Bolder"),
            cls._text(alert.recommended_action),
        ]

        if alert.affected_issues:
            body.extend(
                cls._list_section(
                    "Affected issues",
                    alert.affected_issues,
                )
            )

        return cls._card(body)

    @classmethod
    def build_alert_batch_card(
        cls,
        alerts: List[Alert],
    ) -> dict:
        """Build a grouped card for multiple alerts."""

        if not alerts:
            return cls._card([
                cls._text(
                    "Sprint Alert Summary",
                    weight="Bolder",
                    size="Large",
                ),
                cls._text("No alerts to report."),
            ])

        severity_counts = {
            severity: sum(
                1 for alert in alerts
                if alert.severity == severity
            )
            for severity in AlertSeverity
        }

        body = [
            cls._text(
                "Sprint Alert Summary",
                weight="Bolder",
                size="Large",
            ),
            cls._text(
                f"{len(alerts)} alert(s) generated",
                weight="Bolder",
            ),
            cls._facts({
                "Critical": severity_counts[AlertSeverity.CRITICAL],
                "High": severity_counts[AlertSeverity.HIGH],
                "Medium": severity_counts[AlertSeverity.MEDIUM],
                "Low": severity_counts[AlertSeverity.LOW],
            }),
        ]

        for alert in alerts[:cls.MAX_DISPLAY_ITEMS]:
            body.extend([
                cls._text(
                    f"{cls._value(alert.severity).upper()} — "
                    f"{cls._value(alert.alert_type)}",
                    weight="Bolder",
                ),
                cls._text(alert.message),
                cls._text(
                    f"Recommended: {alert.recommended_action}",
                    size="Small",
                ),
            ])

        remaining = len(alerts) - cls.MAX_DISPLAY_ITEMS

        if remaining > 0:
            body.append(
                cls._text(f"+ {remaining} additional alert(s)")
            )

        return cls._card(body)

    @classmethod
    def build_daily_standup_card(
        cls,
        summary: DailySummary,
    ) -> dict:
        """Build a daily standup summary card."""

        body = [
            cls._text(
                f"Daily Standup: {summary.sprint_name}",
                weight="Bolder",
                size="Large",
            ),
            cls._text(
                f"Health: {summary.health_classification}",
                weight="Bolder",
            ),
            cls._facts({
                "Health score": f"{summary.health_score}/100",
                "Completion": f"{summary.completion_percentage:.1f}%",
                "Completion probability": (
                    f"{summary.completion_probability:.1f}%"
                ),
                "Spillover risk": summary.spillover_risk,
                "Generated": cls._timestamp(summary.generated_at),
            }),
        ]

        body.extend(
            cls._list_section(
                "Completed today",
                summary.completed_today,
                "Good",
            )
        )
        body.extend(
            cls._list_section(
                "In progress",
                summary.in_progress,
            )
        )
        body.extend(
            cls._list_section(
                "Blockers",
                summary.blockers,
                "Attention",
            )
        )
        body.extend(
            cls._list_section(
                "Stale issues",
                summary.stale_issues,
                "Warning",
            )
        )
        body.extend(
            cls._list_section(
                "Top risks",
                summary.top_risks,
                "Attention",
            )
        )
        body.extend(
            cls._list_section(
                "Recommended focus",
                summary.recommended_focus,
            )
        )

        actions = []

        if summary.jira_board_url:
            actions.append({
                "type": "Action.OpenUrl",
                "title": "Open Jira Board",
                "url": summary.jira_board_url,
            })

        return cls._card(body, actions)

    @classmethod
    def build_retrospective_card(
        cls,
        retrospective: Retrospective,
    ) -> dict:
        """Build a sprint retrospective summary card."""

        body = [
            cls._text(
                f"Sprint Retrospective: {retrospective.sprint_name}",
                weight="Bolder",
                size="Large",
            ),
            cls._facts({
                "Planned points": retrospective.planned_story_points,
                "Delivered points": retrospective.delivered_story_points,
                "Completion rate": f"{retrospective.completion_rate:.1f}%",
                "Velocity": retrospective.velocity,
                "Spillover points": retrospective.spillover_story_points,
                "Generated": cls._timestamp(retrospective.generated_at),
            }),
        ]

        body.extend(
            cls._list_section(
                "Spillover issues",
                retrospective.spillover_issues,
                "Warning",
            )
        )
        body.extend(
            cls._list_section(
                "Bottleneck issues",
                retrospective.bottleneck_issues,
                "Attention",
            )
        )
        body.extend(
            cls._list_section(
                "Common blockers",
                retrospective.common_blockers,
            )
        )
        body.extend(
            cls._list_section(
                "Action items for next sprint",
                retrospective.action_items,
                "Good",
            )
        )

        return cls._card(body)
