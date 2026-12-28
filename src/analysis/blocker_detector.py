
"""Blocker detection and analysis."""

from datetime import datetime
from typing import Dict, List

from src.logger import get_logger
from src.models import Issue, IssueStatus, Sprint

logger = get_logger(__name__)


class BlockerDetector:
    """Detects and analyzes blockers in sprint issues."""

    BLOCKED_THRESHOLD_HOURS = 24
    STAGNANT_THRESHOLD_HOURS = 48

    def __init__(self):
        """Initialize blocker detector."""
        pass

    def detect_blockers(self, sprint: Sprint) -> List[Dict]:
        """Detect all blockers in a sprint."""
        blockers = []

        try:
            blockers.extend(self._detect_label_blockers(sprint))
            blockers.extend(self._detect_stagnation_blockers(sprint))
            blockers.extend(self._detect_dependency_blockers(sprint))

            unique_blockers = self._deduplicate_blockers(blockers)

            logger.info(
                "Detected blockers",
                sprint_id=sprint.id,
                blocker_count=len(unique_blockers),
            )

            return unique_blockers

        except Exception as e:
            logger.error(
                "Failed to detect blockers",
                sprint_id=sprint.id,
                error=str(e),
            )
            raise

    def _detect_label_blockers(self, sprint: Sprint) -> List[Dict]:
        """Detect blockers using blocked status or blocked label."""
        blockers = []

        for issue in sprint.issues:
            has_blocked_label = any(
                label.lower() == "blocked"
                for label in (issue.labels or [])
            )

            is_blocked_status = issue.status == IssueStatus.BLOCKED

            if not (has_blocked_label or is_blocked_status):
                continue

            age = issue.age_in_status()

            # Label-only blockers must exceed 24 hours.
            # Explicit BLOCKED status is detected immediately.
            if has_blocked_label and not is_blocked_status:
                if age <= self.BLOCKED_THRESHOLD_HOURS:
                    continue

            blockers.append({
                "issue_key": issue.key,
                "issue_summary": issue.summary,
                "reason": (
                    "Blocked status"
                    if is_blocked_status
                    else "Blocked label"
                ),
                "severity": self._calculate_severity(issue, age),
                "age_hours": age,
                "assignee": issue.assignee,
                "story_points": issue.story_points or 0,
                "detected_at": datetime.utcnow(),
            })

        return blockers

    def _detect_stagnation_blockers(self, sprint: Sprint) -> List[Dict]:
        """Detect blockers by stagnation (no progress for 2+ days)."""
        blockers = []

        for issue in sprint.issues:
            if issue.is_done():
                continue

            age = issue.age_in_status()

            if age > self.STAGNANT_THRESHOLD_HOURS:
                blockers.append({
                    "issue_key": issue.key,
                    "issue_summary": issue.summary,
                    "reason": "Stagnant (no progress)",
                    "severity": self._calculate_severity(issue, age),
                    "age_hours": age,
                    "assignee": issue.assignee,
                    "story_points": issue.story_points or 0,
                    "detected_at": datetime.utcnow(),
                })

        return blockers

    def _detect_dependency_blockers(self, sprint: Sprint) -> List[Dict]:
        """Detect blockers by unresolved dependencies."""
        blockers = []

        issue_map = {issue.key: issue for issue in sprint.issues}

        for issue in sprint.issues:
            if issue.is_done():
                continue

            if issue.dependencies:
                for dep_key in issue.dependencies:
                    dep_issue = issue_map.get(dep_key)

                    if dep_issue is None or not dep_issue.is_done():
                        blockers.append({
                            "issue_key": issue.key,
                            "issue_summary": issue.summary,
                            "reason": f"Blocked by {dep_key}",
                            "severity": "High",
                            "age_hours": issue.age_in_status(),
                            "assignee": issue.assignee,
                            "story_points": issue.story_points or 0,
                            "blocked_by": dep_key,
                            "detected_at": datetime.utcnow(),
                        })

        return blockers

    def _calculate_severity(
        self, issue: Issue, age_hours: int
    ) -> str:
        """Calculate blocker severity."""
        if (issue.story_points or 0) >= 8 and age_hours > 72:
            return "Critical"

        if age_hours > 48:
            return "High"

        return "Medium"

    def _deduplicate_blockers(self, blockers: List[Dict]) -> List[Dict]:
        """Deduplicate blockers by issue key, keeping highest severity."""
        seen = {}
        severity_order = {"Critical": 3, "High": 2, "Medium": 1}

        for blocker in blockers:
            key = blocker["issue_key"]

            if key not in seen:
                seen[key] = blocker
            else:
                current = severity_order.get(
                    seen[key]["severity"], 0
                )
                new = severity_order.get(blocker["severity"], 0)

                if new > current:
                    seen[key] = blocker

        return list(seen.values())

    def get_affected_issues(
        self, sprint: Sprint, blocker_key: str
    ) -> List[Issue]:
        """Get all issues affected by a blocker."""
        return [
            issue
            for issue in sprint.issues
            if issue.dependencies and blocker_key in issue.dependencies
        ]

    def get_blocker_impact(
        self, sprint: Sprint, blocker_key: str
    ) -> Dict:
        """Calculate the impact of a blocker."""
        affected_issues = self.get_affected_issues(sprint, blocker_key)

        total_affected_points = sum(
            issue.story_points or 0 for issue in affected_issues
        )

        return {
            "blocker_key": blocker_key,
            "affected_issues_count": len(affected_issues),
            "affected_story_points": total_affected_points,
            "affected_issues": [issue.key for issue in affected_issues],
        }

    def get_critical_blockers(self, blockers: List[Dict]) -> List[Dict]:
        """Get only critical blockers."""
        return [
            blocker
            for blocker in blockers
            if blocker.get("severity") == "Critical"
        ]

    def get_blocker_summary(self, blockers: List[Dict]) -> Dict:
        """Get summary statistics for blockers."""
        if not blockers:
            return {
                "total_blockers": 0,
                "critical_count": 0,
                "high_count": 0,
                "medium_count": 0,
                "total_affected_points": 0,
            }

        severity_counts = {
            "Critical": 0,
            "High": 0,
            "Medium": 0,
        }

        for blocker in blockers:
            severity = blocker.get("severity", "Medium")
            severity_counts[severity] = (
                severity_counts.get(severity, 0) + 1
            )

        total_affected_points = sum(
            blocker.get("story_points", 0)
            for blocker in blockers
        )

        return {
            "total_blockers": len(blockers),
            "critical_count": severity_counts["Critical"],
            "high_count": severity_counts["High"],
            "medium_count": severity_counts["Medium"],
            "total_affected_points": total_affected_points,
        }
