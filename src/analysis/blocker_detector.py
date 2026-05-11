"""Blocker detection and analysis."""

from datetime import datetime, timedelta
from typing import Dict, List, Set

from src.logger import get_logger
from src.models import Issue, IssueStatus, Sprint

logger = get_logger(__name__)


class BlockerDetector:
    """Detects and analyzes blockers in sprint issues."""

    # Thresholds
    BLOCKED_THRESHOLD_HOURS = 24
    STAGNANT_THRESHOLD_HOURS = 48

    def __init__(self):
        """Initialize blocker detector."""
        pass

    def detect_blockers(self, sprint: Sprint) -> List[Dict]:
        """
        Detect all blockers in a sprint.

        Args:
            sprint: Sprint to analyze

        Returns:
            List of blocker dictionaries with details
        """
        blockers = []

        try:
            # Detect blockers by label
            label_blockers = self._detect_label_blockers(sprint)
            blockers.extend(label_blockers)

            # Detect blockers by stagnation
            stagnation_blockers = self._detect_stagnation_blockers(sprint)
            blockers.extend(stagnation_blockers)

            # Detect blockers by dependencies
            dependency_blockers = self._detect_dependency_blockers(sprint)
            blockers.extend(dependency_blockers)

            # Deduplicate blockers
            unique_blockers = self._deduplicate_blockers(blockers)

            logger.info(
                "Detected blockers",
                sprint_id=sprint.id,
                blocker_count=len(unique_blockers),
            )

            return unique_blockers

        except Exception as e:
            logger.error("Failed to detect blockers", sprint_id=sprint.id, error=str(e))
            raise

    def _detect_label_blockers(self, sprint: Sprint) -> List[Dict]:
        """Detect blockers using 'blocked' label."""
        blockers = []

        for issue in sprint.issues:
            if issue.labels and any(label.lower() == "blocked" for label in issue.labels):
                # Check if blocked for more than threshold
                age = issue.age_in_status()
                if age > self.BLOCKED_THRESHOLD_HOURS:
                    blocker = {
                        "issue_key": issue.key,
                        "issue_summary": issue.summary,
                        "reason": "Blocked label",
                        "severity": self._calculate_severity(issue, age),
                        "age_hours": age,
                        "assignee": issue.assignee,
                        "story_points": issue.story_points or 0,
                        "detected_at": datetime.utcnow(),
                    }
                    blockers.append(blocker)

        return blockers

    def _detect_stagnation_blockers(self, sprint: Sprint) -> List[Dict]:
        """Detect blockers by stagnation (no progress for 2+ days)."""
        blockers = []

        for issue in sprint.issues:
            if issue.is_done():
                continue

            age = issue.age_in_status()
            if age > self.STAGNANT_THRESHOLD_HOURS:
                blocker = {
                    "issue_key": issue.key,
                    "issue_summary": issue.summary,
                    "reason": "Stagnant (no progress)",
                    "severity": self._calculate_severity(issue, age),
                    "age_hours": age,
                    "assignee": issue.assignee,
                    "story_points": issue.story_points or 0,
                    "detected_at": datetime.utcnow(),
                }
                blockers.append(blocker)

        return blockers

    def _detect_dependency_blockers(self, sprint: Sprint) -> List[Dict]:
        """Detect blockers by unresolved dependencies."""
        blockers = []

        # Build a map of issue keys to issues
        issue_map = {issue.key: issue for issue in sprint.issues}

        for issue in sprint.issues:
            if issue.is_done():
                continue

            # Check if issue has dependencies
            if issue.dependencies:
                for dep_key in issue.dependencies:
                    dep_issue = issue_map.get(dep_key)

                    # If dependency is not in sprint or not done, it's a blocker
                    if dep_issue is None or not dep_issue.is_done():
                        blocker = {
                            "issue_key": issue.key,
                            "issue_summary": issue.summary,
                            "reason": f"Blocked by {dep_key}",
                            "severity": "High",
                            "age_hours": issue.age_in_status(),
                            "assignee": issue.assignee,
                            "story_points": issue.story_points or 0,
                            "blocked_by": dep_key,
                            "detected_at": datetime.utcnow(),
                        }
                        blockers.append(blocker)

        return blockers

    def _calculate_severity(self, issue: Issue, age_hours: int) -> str:
        """
        Calculate blocker severity.

        Args:
            issue: The blocked issue
            age_hours: How long the issue has been blocked

        Returns:
            Severity level: "Critical", "High", or "Medium"
        """
        # Critical if high story points and blocked for long time
        if (issue.story_points or 0) >= 8 and age_hours > 72:
            return "Critical"

        # High if blocked for more than 48 hours
        if age_hours > 48:
            return "High"

        # Medium otherwise
        return "Medium"

    def _deduplicate_blockers(self, blockers: List[Dict]) -> List[Dict]:
        """
        Deduplicate blockers by issue key.

        Keeps the blocker with highest severity.
        """
        seen = {}

        for blocker in blockers:
            key = blocker["issue_key"]

            if key not in seen:
                seen[key] = blocker
            else:
                # Keep the one with higher severity
                severity_order = {"Critical": 3, "High": 2, "Medium": 1}
                current_severity = severity_order.get(seen[key]["severity"], 0)
                new_severity = severity_order.get(blocker["severity"], 0)

                if new_severity > current_severity:
                    seen[key] = blocker

        return list(seen.values())

    def get_affected_issues(self, sprint: Sprint, blocker_key: str) -> List[Issue]:
        """
        Get all issues affected by a blocker.

        Args:
            sprint: Sprint to analyze
            blocker_key: Key of the blocking issue

        Returns:
            List of affected issues
        """
        affected = []

        for issue in sprint.issues:
            if issue.dependencies and blocker_key in issue.dependencies:
                affected.append(issue)

        return affected

    def get_blocker_impact(self, sprint: Sprint, blocker_key: str) -> Dict:
        """
        Calculate the impact of a blocker.

        Args:
            sprint: Sprint to analyze
            blocker_key: Key of the blocking issue

        Returns:
            Dictionary with impact metrics
        """
        affected_issues = self.get_affected_issues(sprint, blocker_key)

        total_affected_points = sum(issue.story_points or 0 for issue in affected_issues)
        affected_count = len(affected_issues)

        return {
            "blocker_key": blocker_key,
            "affected_issues_count": affected_count,
            "affected_story_points": total_affected_points,
            "affected_issues": [issue.key for issue in affected_issues],
        }

    def get_critical_blockers(self, blockers: List[Dict]) -> List[Dict]:
        """
        Get only critical blockers.

        Args:
            blockers: List of all blockers

        Returns:
            List of critical blockers
        """
        return [b for b in blockers if b.get("severity") == "Critical"]

    def get_blocker_summary(self, blockers: List[Dict]) -> Dict:
        """
        Get summary statistics for blockers.

        Args:
            blockers: List of all blockers

        Returns:
            Dictionary with summary statistics
        """
        if not blockers:
            return {
                "total_blockers": 0,
                "critical_count": 0,
                "high_count": 0,
                "medium_count": 0,
                "total_affected_points": 0,
            }

        severity_counts = {"Critical": 0, "High": 0, "Medium": 0}

        for blocker in blockers:
            severity = blocker.get("severity", "Medium")
            severity_counts[severity] = severity_counts.get(severity, 0) + 1

        total_affected_points = sum(b.get("story_points", 0) for b in blockers)

        return {
            "total_blockers": len(blockers),
            "critical_count": severity_counts["Critical"],
            "high_count": severity_counts["High"],
            "medium_count": severity_counts["Medium"],
            "total_affected_points": total_affected_points,
        }
