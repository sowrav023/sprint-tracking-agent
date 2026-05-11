"""Slack message formatting for reports and alerts."""

from typing import Dict, List

from src.models import Alert, AlertSeverity, DailySummary, Retrospective


class SlackFormatter:
    """Formats reports and alerts for Slack messages."""

    # Emoji indicators
    EMOJI_HEALTH_GREEN = "🟢"
    EMOJI_HEALTH_YELLOW = "🟡"
    EMOJI_HEALTH_RED = "🔴"
    EMOJI_BLOCKER = "🚫"
    EMOJI_RISK = "⚠️"
    EMOJI_COMPLETE = "✅"
    EMOJI_PROGRESS = "🔄"
    EMOJI_ALERT = "🔔"
    EMOJI_CRITICAL = "🚨"

    @staticmethod
    def format_daily_standup(summary: DailySummary) -> Dict:
        """
        Format daily standup report as Slack message.

        Args:
            summary: Daily summary

        Returns:
            Slack message blocks
        """
        health_emoji = SlackFormatter._get_health_emoji(summary.health_classification)

        blocks = [
            # Header
            {
                "type": "header",
                "text": {
                    "type": "plain_text",
                    "text": f"{health_emoji} {summary.sprint_name} - Daily Standup",
                    "emoji": True,
                },
            },
            # Health and Metrics Section
            {
                "type": "section",
                "fields": [
                    {
                        "type": "mrkdwn",
                        "text": f"*Health Score*\n{summary.health_score}/100 ({summary.health_classification})",
                    },
                    {
                        "type": "mrkdwn",
                        "text": f"*Completion*\n{summary.completion_percentage:.0f}%",
                    },
                    {
                        "type": "mrkdwn",
                        "text": f"*Completion Probability*\n{summary.completion_probability:.0f}%",
                    },
                    {
                        "type": "mrkdwn",
                        "text": f"*Spillover Risk*\n{summary.spillover_risk}",
                    },
                ],
            },
            {"type": "divider"},
        ]

        # Completed Today Section
        if summary.completed_today:
            completed_text = "\n".join([f"• {key}" for key in summary.completed_today[:5]])
            if len(summary.completed_today) > 5:
                completed_text += f"\n• ... and {len(summary.completed_today) - 5} more"

            blocks.append(
                {
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": f"{SlackFormatter.EMOJI_COMPLETE} *Completed Today*\n{completed_text}",
                    },
                }
            )

        # Blockers Section
        if summary.blockers:
            blocker_text = "\n".join([f"• {key}" for key in summary.blockers[:3]])
            if len(summary.blockers) > 3:
                blocker_text += f"\n• ... and {len(summary.blockers) - 3} more"

            blocks.append(
                {
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": f"{SlackFormatter.EMOJI_BLOCKER} *Blockers ({len(summary.blockers)})*\n{blocker_text}",
                    },
                }
            )

        # At-Risk Issues Section
        if summary.at_risk_issues:
            risk_text = "\n".join([f"• {key}" for key in summary.at_risk_issues[:3]])
            blocks.append(
                {
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": f"{SlackFormatter.EMOJI_RISK} *At-Risk Issues*\n{risk_text}",
                    },
                }
            )

        # Recommended Focus Section
        if summary.recommended_focus:
            focus_text = "\n".join(summary.recommended_focus[:3])
            blocks.append(
                {
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": f"*Recommended Focus*\n{focus_text}",
                    },
                }
            )

        # Stale Issues Section
        if summary.stale_issues:
            stale_text = "\n".join([f"• {key}" for key in summary.stale_issues[:3]])
            blocks.append(
                {
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": f"*Stale Issues ({len(summary.stale_issues)})*\n{stale_text}",
                    },
                }
            )

        # Overloaded Engineers Section
        if summary.overloaded_engineers:
            overloaded_text = "\n".join([f"• {name}" for name in summary.overloaded_engineers])
            blocks.append(
                {
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": f"*Overloaded Engineers*\n{overloaded_text}",
                    },
                }
            )

        # Footer with link and timestamp
        footer_text = f"Generated at {summary.generated_at.strftime('%H:%M %Z')}"
        if summary.jira_board_url:
            footer_text += f" | <{summary.jira_board_url}|View Sprint Board>"

        blocks.append(
            {
                "type": "context",
                "elements": [
                    {
                        "type": "mrkdwn",
                        "text": footer_text,
                    }
                ],
            }
        )

        return {"blocks": blocks, "text": f"{summary.sprint_name} - Daily Standup"}

    @staticmethod
    def format_retrospective(retrospective: Retrospective) -> Dict:
        """
        Format retrospective report as Slack message.

        Args:
            retrospective: Retrospective report

        Returns:
            Slack message blocks
        """
        blocks = [
            # Header
            {
                "type": "header",
                "text": {
                    "type": "plain_text",
                    "text": f"📊 {retrospective.sprint_name} - Retrospective",
                    "emoji": True,
                },
            },
            # Metrics Section
            {
                "type": "section",
                "fields": [
                    {
                        "type": "mrkdwn",
                        "text": f"*Planned*\n{retrospective.planned_story_points} points",
                    },
                    {
                        "type": "mrkdwn",
                        "text": f"*Delivered*\n{retrospective.delivered_story_points} points",
                    },
                    {
                        "type": "mrkdwn",
                        "text": f"*Completion Rate*\n{retrospective.completion_rate:.0f}%",
                    },
                    {
                        "type": "mrkdwn",
                        "text": f"*Velocity*\n{retrospective.velocity:.0f} points",
                    },
                ],
            },
            {"type": "divider"},
        ]

        # Spillover Section
        if retrospective.spillover_issues:
            spillover_text = "\n".join([f"• {key}" for key in retrospective.spillover_issues[:3]])
            if len(retrospective.spillover_issues) > 3:
                spillover_text += f"\n• ... and {len(retrospective.spillover_issues) - 3} more"

            blocks.append(
                {
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": f"*Spillover Issues ({retrospective.spillover_story_points} points)*\n{spillover_text}",
                    },
                }
            )

        # Bottleneck Issues Section
        if retrospective.bottleneck_issues:
            bottleneck_text = "\n".join([f"• {key}" for key in retrospective.bottleneck_issues[:3]])
            blocks.append(
                {
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": f"*Bottleneck Issues*\n{bottleneck_text}",
                    },
                }
            )

        # Common Blockers Section
        if retrospective.common_blockers:
            blocker_text = "\n".join([f"• {reason}" for reason in retrospective.common_blockers])
            blocks.append(
                {
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": f"*Common Blockers*\n{blocker_text}",
                    },
                }
            )

        # Action Items Section
        if retrospective.action_items:
            action_text = "\n".join([f"• {item}" for item in retrospective.action_items])
            blocks.append(
                {
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": f"*Action Items for Next Sprint*\n{action_text}",
                    },
                }
            )

        # Comparison Section
        if retrospective.comparison_to_previous:
            comparison = retrospective.comparison_to_previous
            trend = comparison.get("velocity_trend_percentage", 0)
            trend_emoji = "📈" if trend > 0 else "📉" if trend < 0 else "➡️"

            blocks.append(
                {
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": f"{trend_emoji} *Velocity Trend*\n{trend:+.0f}% vs previous sprints",
                    },
                }
            )

        # Footer
        blocks.append(
            {
                "type": "context",
                "elements": [
                    {
                        "type": "mrkdwn",
                        "text": f"Generated at {retrospective.generated_at.strftime('%H:%M %Z')}",
                    }
                ],
            }
        )

        return {"blocks": blocks, "text": f"{retrospective.sprint_name} - Retrospective"}

    @staticmethod
    def format_alert(alert: Alert) -> Dict:
        """
        Format alert as Slack message.

        Args:
            alert: Alert to format

        Returns:
            Slack message blocks
        """
        severity_emoji = SlackFormatter._get_severity_emoji(alert.severity)
        severity_color = SlackFormatter._get_severity_color(alert.severity)

        blocks = [
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"{severity_emoji} *{alert.alert_type.value}*\n{alert.message}",
                },
            },
            {
                "type": "section",
                "fields": [
                    {
                        "type": "mrkdwn",
                        "text": f"*Severity*\n{alert.severity.value}",
                    },
                    {
                        "type": "mrkdwn",
                        "text": f"*Issue*\n{alert.issue_key or 'N/A'}",
                    },
                ],
            },
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"*Recommended Action*\n{alert.recommended_action}",
                },
            },
        ]

        if alert.affected_issues:
            affected_text = ", ".join(alert.affected_issues[:5])
            if len(alert.affected_issues) > 5:
                affected_text += f", ... and {len(alert.affected_issues) - 5} more"

            blocks.append(
                {
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": f"*Affected Issues*\n{affected_text}",
                    },
                }
            )

        blocks.append(
            {
                "type": "context",
                "elements": [
                    {
                        "type": "mrkdwn",
                        "text": f"Alert ID: {alert.alert_id} | {alert.timestamp.strftime('%H:%M %Z')}",
                    }
                ],
            }
        )

        return {
            "blocks": blocks,
            "text": f"{alert.alert_type.value}: {alert.message}",
            "color": severity_color,
        }

    @staticmethod
    def format_alert_batch(alerts: List[Alert]) -> Dict:
        """
        Format multiple alerts as a single Slack message.

        Args:
            alerts: List of alerts to format

        Returns:
            Slack message blocks
        """
        blocks = [
            {
                "type": "header",
                "text": {
                    "type": "plain_text",
                    "text": f"🔔 {len(alerts)} Alert(s)",
                    "emoji": True,
                },
            }
        ]

        # Group alerts by severity
        critical_alerts = [a for a in alerts if a.severity == AlertSeverity.CRITICAL]
        high_alerts = [a for a in alerts if a.severity == AlertSeverity.HIGH]
        medium_alerts = [a for a in alerts if a.severity == AlertSeverity.MEDIUM]
        low_alerts = [a for a in alerts if a.severity == AlertSeverity.LOW]

        # Add critical alerts
        if critical_alerts:
            critical_text = "\n".join([f"🚨 {a.message}" for a in critical_alerts[:3]])
            if len(critical_alerts) > 3:
                critical_text += f"\n... and {len(critical_alerts) - 3} more critical alerts"

            blocks.append(
                {
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": f"*Critical ({len(critical_alerts)})*\n{critical_text}",
                    },
                }
            )

        # Add high alerts
        if high_alerts:
            high_text = "\n".join([f"⚠️ {a.message}" for a in high_alerts[:3]])
            if len(high_alerts) > 3:
                high_text += f"\n... and {len(high_alerts) - 3} more high alerts"

            blocks.append(
                {
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": f"*High ({len(high_alerts)})*\n{high_text}",
                    },
                }
            )

        # Add medium alerts
        if medium_alerts:
            medium_text = "\n".join([f"ℹ️ {a.message}" for a in medium_alerts[:2]])
            if len(medium_alerts) > 2:
                medium_text += f"\n... and {len(medium_alerts) - 2} more medium alerts"

            blocks.append(
                {
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": f"*Medium ({len(medium_alerts)})*\n{medium_text}",
                    },
                }
            )

        blocks.append(
            {
                "type": "context",
                "elements": [
                    {
                        "type": "mrkdwn",
                        "text": f"Generated at {datetime.utcnow().strftime('%H:%M %Z')}",
                    }
                ],
            }
        )

        return {"blocks": blocks, "text": f"{len(alerts)} Alert(s)"}

    @staticmethod
    def _get_health_emoji(classification: str) -> str:
        """Get emoji for health classification."""
        if classification == "Green":
            return SlackFormatter.EMOJI_HEALTH_GREEN
        elif classification == "Yellow":
            return SlackFormatter.EMOJI_HEALTH_YELLOW
        else:
            return SlackFormatter.EMOJI_HEALTH_RED

    @staticmethod
    def _get_severity_emoji(severity: AlertSeverity) -> str:
        """Get emoji for alert severity."""
        if severity == AlertSeverity.CRITICAL:
            return SlackFormatter.EMOJI_CRITICAL
        elif severity == AlertSeverity.HIGH:
            return SlackFormatter.EMOJI_RISK
        elif severity == AlertSeverity.MEDIUM:
            return SlackFormatter.EMOJI_ALERT
        else:
            return "ℹ️"

    @staticmethod
    def _get_severity_color(severity: AlertSeverity) -> str:
        """Get color for alert severity."""
        if severity == AlertSeverity.CRITICAL:
            return "#FF0000"  # Red
        elif severity == AlertSeverity.HIGH:
            return "#FF9900"  # Orange
        elif severity == AlertSeverity.MEDIUM:
            return "#FFFF00"  # Yellow
        else:
            return "#0099FF"  # Blue


# Import datetime for formatting
from datetime import datetime
