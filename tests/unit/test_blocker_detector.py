"""Tests for blocker detector."""

from datetime import datetime, timedelta

import pytest

from src.analysis.blocker_detector import BlockerDetector
from src.models import Issue, IssueStatus, Sprint, SprintState


class TestBlockerDetectorInitialization:
    """Test blocker detector initialization."""

    def test_blocker_detector_creation(self):
        """Test creating a blocker detector."""
        detector = BlockerDetector()
        assert detector is not None


class TestLabelBlockerDetection:
    """Test detection of blockers by label."""

    def test_detect_blocked_label(self):
        """Test detecting issues with 'blocked' label."""
        detector = BlockerDetector()

        issue = Issue(
            key="TEST-1",
            summary="Blocked issue",
            status=IssueStatus.IN_PROGRESS,
            story_points=5,
            issue_type="Story",
            created_date=datetime.utcnow() - timedelta(days=2),
            updated_date=datetime.utcnow() - timedelta(days=2),
            status_changed_date=datetime.utcnow() - timedelta(days=2),
            labels=["blocked"],
        )

        sprint = Sprint(
            id="1",
            name="Sprint 1",
            board_id="TEST",
            start_date=datetime.utcnow(),
            end_date=datetime.utcnow() + timedelta(days=14),
            state=SprintState.ACTIVE,
            issues=[issue],
        )

        blockers = detector.detect_blockers(sprint)
        assert len(blockers) > 0
        assert blockers[0]["issue_key"] == "TEST-1"
        assert blockers[0]["reason"] == "Blocked label"

    def test_no_blockers_when_recently_blocked(self):
        """Test that recently blocked issues are not detected."""
        detector = BlockerDetector()

        issue = Issue(
            key="TEST-1",
            summary="Recently blocked",
            status=IssueStatus.IN_PROGRESS,
            story_points=5,
            issue_type="Story",
            created_date=datetime.utcnow(),
            updated_date=datetime.utcnow(),
            status_changed_date=datetime.utcnow() - timedelta(hours=1),
            labels=["blocked"],
        )

        sprint = Sprint(
            id="1",
            name="Sprint 1",
            board_id="TEST",
            start_date=datetime.utcnow(),
            end_date=datetime.utcnow() + timedelta(days=14),
            state=SprintState.ACTIVE,
            issues=[issue],
        )

        blockers = detector.detect_blockers(sprint)
        # Should not detect because blocked for less than 24 hours
        assert len(blockers) == 0


class TestStagnationBlockerDetection:
    """Test detection of blockers by stagnation."""

    def test_detect_stagnant_issue(self):
        """Test detecting stagnant issues."""
        detector = BlockerDetector()

        issue = Issue(
            key="TEST-1",
            summary="Stagnant issue",
            status=IssueStatus.IN_PROGRESS,
            story_points=5,
            issue_type="Story",
            created_date=datetime.utcnow() - timedelta(days=3),
            updated_date=datetime.utcnow() - timedelta(days=3),
            status_changed_date=datetime.utcnow() - timedelta(days=3),
        )

        sprint = Sprint(
            id="1",
            name="Sprint 1",
            board_id="TEST",
            start_date=datetime.utcnow(),
            end_date=datetime.utcnow() + timedelta(days=14),
            state=SprintState.ACTIVE,
            issues=[issue],
        )

        blockers = detector.detect_blockers(sprint)
        assert len(blockers) > 0
        assert blockers[0]["issue_key"] == "TEST-1"
        assert "Stagnant" in blockers[0]["reason"]


class TestDependencyBlockerDetection:
    """Test detection of blockers by dependencies."""

    def test_detect_dependency_blocker(self):
        """Test detecting issues blocked by dependencies."""
        detector = BlockerDetector()

        blocking_issue = Issue(
            key="TEST-1",
            summary="Blocking issue",
            status=IssueStatus.IN_PROGRESS,
            story_points=5,
            issue_type="Story",
            created_date=datetime.utcnow(),
            updated_date=datetime.utcnow(),
            status_changed_date=datetime.utcnow(),
        )

        blocked_issue = Issue(
            key="TEST-2",
            summary="Blocked by TEST-1",
            status=IssueStatus.TODO,
            story_points=3,
            issue_type="Story",
            created_date=datetime.utcnow(),
            updated_date=datetime.utcnow(),
            status_changed_date=datetime.utcnow(),
            dependencies=["TEST-1"],
        )

        sprint = Sprint(
            id="1",
            name="Sprint 1",
            board_id="TEST",
            start_date=datetime.utcnow(),
            end_date=datetime.utcnow() + timedelta(days=14),
            state=SprintState.ACTIVE,
            issues=[blocking_issue, blocked_issue],
        )

        blockers = detector.detect_blockers(sprint)
        assert len(blockers) > 0
        assert any(b["issue_key"] == "TEST-2" for b in blockers)


class TestBlockerSeverity:
    """Test blocker severity calculation."""

    def test_critical_severity(self):
        """Test critical severity for high-point blocked issues."""
        detector = BlockerDetector()

        issue = Issue(
            key="TEST-1",
            summary="Critical blocker",
            status=IssueStatus.IN_PROGRESS,
            story_points=13,
            issue_type="Story",
            created_date=datetime.utcnow() - timedelta(days=4),
            updated_date=datetime.utcnow() - timedelta(days=4),
            status_changed_date=datetime.utcnow() - timedelta(days=4),
            labels=["blocked"],
        )

        sprint = Sprint(
            id="1",
            name="Sprint 1",
            board_id="TEST",
            start_date=datetime.utcnow(),
            end_date=datetime.utcnow() + timedelta(days=14),
            state=SprintState.ACTIVE,
            issues=[issue],
        )

        blockers = detector.detect_blockers(sprint)
        assert len(blockers) > 0
        assert blockers[0]["severity"] == "Critical"

    def test_high_severity(self):
        """Test high severity for long-blocked issues."""
        detector = BlockerDetector()

        issue = Issue(
            key="TEST-1",
            summary="High severity blocker",
            status=IssueStatus.IN_PROGRESS,
            story_points=5,
            issue_type="Story",
            created_date=datetime.utcnow() - timedelta(days=3),
            updated_date=datetime.utcnow() - timedelta(days=3),
            status_changed_date=datetime.utcnow() - timedelta(days=3),
            labels=["blocked"],
        )

        sprint = Sprint(
            id="1",
            name="Sprint 1",
            board_id="TEST",
            start_date=datetime.utcnow(),
            end_date=datetime.utcnow() + timedelta(days=14),
            state=SprintState.ACTIVE,
            issues=[issue],
        )

        blockers = detector.detect_blockers(sprint)
        assert len(blockers) > 0
        assert blockers[0]["severity"] == "High"


class TestBlockerDeduplication:
    """Test blocker deduplication."""

    def test_deduplicate_same_issue(self):
        """Test that same issue is not reported twice."""
        detector = BlockerDetector()

        issue = Issue(
            key="TEST-1",
            summary="Blocked and stagnant",
            status=IssueStatus.IN_PROGRESS,
            story_points=5,
            issue_type="Story",
            created_date=datetime.utcnow() - timedelta(days=3),
            updated_date=datetime.utcnow() - timedelta(days=3),
            status_changed_date=datetime.utcnow() - timedelta(days=3),
            labels=["blocked"],
        )

        sprint = Sprint(
            id="1",
            name="Sprint 1",
            board_id="TEST",
            start_date=datetime.utcnow(),
            end_date=datetime.utcnow() + timedelta(days=14),
            state=SprintState.ACTIVE,
            issues=[issue],
        )

        blockers = detector.detect_blockers(sprint)
        # Should only report once, even though it matches multiple criteria
        assert len([b for b in blockers if b["issue_key"] == "TEST-1"]) == 1


class TestAffectedIssues:
    """Test getting affected issues."""

    def test_get_affected_issues(self):
        """Test getting issues affected by a blocker."""
        detector = BlockerDetector()

        blocking_issue = Issue(
            key="TEST-1",
            summary="Blocking issue",
            status=IssueStatus.IN_PROGRESS,
            story_points=5,
            issue_type="Story",
            created_date=datetime.utcnow(),
            updated_date=datetime.utcnow(),
            status_changed_date=datetime.utcnow(),
        )

        affected_issue1 = Issue(
            key="TEST-2",
            summary="Affected 1",
            status=IssueStatus.TODO,
            story_points=3,
            issue_type="Story",
            created_date=datetime.utcnow(),
            updated_date=datetime.utcnow(),
            status_changed_date=datetime.utcnow(),
            dependencies=["TEST-1"],
        )

        affected_issue2 = Issue(
            key="TEST-3",
            summary="Affected 2",
            status=IssueStatus.TODO,
            story_points=2,
            issue_type="Story",
            created_date=datetime.utcnow(),
            updated_date=datetime.utcnow(),
            status_changed_date=datetime.utcnow(),
            dependencies=["TEST-1"],
        )

        sprint = Sprint(
            id="1",
            name="Sprint 1",
            board_id="TEST",
            start_date=datetime.utcnow(),
            end_date=datetime.utcnow() + timedelta(days=14),
            state=SprintState.ACTIVE,
            issues=[blocking_issue, affected_issue1, affected_issue2],
        )

        affected = detector.get_affected_issues(sprint, "TEST-1")
        assert len(affected) == 2
        assert affected[0].key == "TEST-2"
        assert affected[1].key == "TEST-3"


class TestBlockerImpact:
    """Test blocker impact calculation."""

    def test_get_blocker_impact(self):
        """Test calculating blocker impact."""
        detector = BlockerDetector()

        blocking_issue = Issue(
            key="TEST-1",
            summary="Blocking issue",
            status=IssueStatus.IN_PROGRESS,
            story_points=5,
            issue_type="Story",
            created_date=datetime.utcnow(),
            updated_date=datetime.utcnow(),
            status_changed_date=datetime.utcnow(),
        )

        affected_issue1 = Issue(
            key="TEST-2",
            summary="Affected 1",
            status=IssueStatus.TODO,
            story_points=3,
            issue_type="Story",
            created_date=datetime.utcnow(),
            updated_date=datetime.utcnow(),
            status_changed_date=datetime.utcnow(),
            dependencies=["TEST-1"],
        )

        affected_issue2 = Issue(
            key="TEST-3",
            summary="Affected 2",
            status=IssueStatus.TODO,
            story_points=2,
            issue_type="Story",
            created_date=datetime.utcnow(),
            updated_date=datetime.utcnow(),
            status_changed_date=datetime.utcnow(),
            dependencies=["TEST-1"],
        )

        sprint = Sprint(
            id="1",
            name="Sprint 1",
            board_id="TEST",
            start_date=datetime.utcnow(),
            end_date=datetime.utcnow() + timedelta(days=14),
            state=SprintState.ACTIVE,
            issues=[blocking_issue, affected_issue1, affected_issue2],
        )

        impact = detector.get_blocker_impact(sprint, "TEST-1")
        assert impact["blocker_key"] == "TEST-1"
        assert impact["affected_issues_count"] == 2
        assert impact["affected_story_points"] == 5


class TestBlockerSummary:
    """Test blocker summary statistics."""

    def test_get_blocker_summary(self):
        """Test getting blocker summary."""
        detector = BlockerDetector()

        blockers = [
            {
                "issue_key": "TEST-1",
                "severity": "Critical",
                "story_points": 5,
            },
            {
                "issue_key": "TEST-2",
                "severity": "High",
                "story_points": 3,
            },
            {
                "issue_key": "TEST-3",
                "severity": "Medium",
                "story_points": 2,
            },
        ]

        summary = detector.get_blocker_summary(blockers)
        assert summary["total_blockers"] == 3
        assert summary["critical_count"] == 1
        assert summary["high_count"] == 1
        assert summary["medium_count"] == 1
        assert summary["total_affected_points"] == 10

    def test_get_blocker_summary_empty(self):
        """Test getting blocker summary with no blockers."""
        detector = BlockerDetector()

        summary = detector.get_blocker_summary([])
        assert summary["total_blockers"] == 0
        assert summary["critical_count"] == 0
