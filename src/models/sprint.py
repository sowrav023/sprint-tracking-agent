"""Sprint and issue domain models."""

from __future__ import annotations

from datetime import UTC, datetime
from enum import Enum
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field, model_validator


def _utc_now_for(dt: datetime) -> datetime:
    """Return current time matching timezone awareness of datetime."""

    return (
        datetime.now(UTC)
        if dt.tzinfo
        else datetime.utcnow()
    )


class IssueStatus(str, Enum):
    """Issue workflow status."""

    TODO = "TODO"
    IN_PROGRESS = "IN_PROGRESS"
    IN_REVIEW = "IN_REVIEW"
    BLOCKED = "BLOCKED"
    DONE = "DONE"
    CLOSED = "CLOSED"
    RESOLVED = "RESOLVED"

    @classmethod
    def _missing_(cls, value):
        if not isinstance(value, str):
            return None

        mapping = {
            "to do": cls.TODO,
            "todo": cls.TODO,
            "idea": cls.TODO,
            "in progress": cls.IN_PROGRESS,
            "in_progress": cls.IN_PROGRESS,
            "in review": cls.IN_REVIEW,
            "in_review": cls.IN_REVIEW,
            "blocked": cls.BLOCKED,
            "done": cls.DONE,
            "closed": cls.CLOSED,
            "resolved": cls.RESOLVED,
        }

        return mapping.get(
            value.strip().lower(),
        )


class IssuePriority(str, Enum):
    """Issue priority."""

    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"

    @classmethod
    def _missing_(cls, value):
        if value is None:
            return cls.MEDIUM

        if not isinstance(value, str):
            return None

        mapping = {
            "low": cls.LOW,
            "medium": cls.MEDIUM,
            "high": cls.HIGH,
            "critical": cls.CRITICAL,
        }

        return mapping.get(
            value.strip().lower(),
        )


class IssueType(str, Enum):
    """Issue type."""

    STORY = "STORY"
    BUG = "BUG"
    TASK = "TASK"
    SPIKE = "SPIKE"

    @classmethod
    def _missing_(cls, value):
        if value is None:
            return cls.TASK

        if not isinstance(value, str):
            return None

        mapping = {
            "story": cls.STORY,
            "bug": cls.BUG,
            "task": cls.TASK,
            "spike": cls.SPIKE,
        }

        return mapping.get(
            value.strip().lower(),
        )


class SprintState(str, Enum):
    """Sprint lifecycle state."""

    FUTURE = "FUTURE"
    PLANNED = "PLANNED"
    ACTIVE = "ACTIVE"
    CLOSED = "CLOSED"

    @classmethod
    def _missing_(cls, value):
        if not isinstance(value, str):
            return None

        mapping = {
            "future": cls.FUTURE,
            "planned": cls.PLANNED,
            "active": cls.ACTIVE,
            "closed": cls.CLOSED,
        }

        return mapping.get(
            value.strip().lower(),
        )


class HealthStatus(str, Enum):
    """Sprint health classification."""

    GREEN = "Green"
    YELLOW = "Yellow"
    RED = "Red"


class Issue(BaseModel):
    """Jira issue model."""

    model_config = ConfigDict(
        use_enum_values=False,
    )

    key: str
    summary: str
    status: IssueStatus

    id: Optional[str] = None
    priority: Optional[IssuePriority] = (
        IssuePriority.MEDIUM
    )
    issue_type: Optional[IssueType] = (
        IssueType.TASK
    )

    assignee: Optional[str] = None
    reporter: Optional[str] = None
    sprint_id: Optional[str] = None
    description: Optional[str] = None

    story_points: int = 0

    created_date: datetime = Field(
        default_factory=datetime.utcnow,
    )

    updated_date: datetime = Field(
        default_factory=datetime.utcnow,
    )

    status_changed_date: datetime = Field(
        default_factory=datetime.utcnow,
    )

    blocked_reason: Optional[str] = None

    labels: List[str] = Field(
        default_factory=list,
    )

    dependencies: List[str] = Field(
        default_factory=list,
    )

    @model_validator(mode="after")
    def set_defaults(self):
        """Populate default values."""

        if self.id is None:
            self.id = self.key

        if self.priority is None:
            self.priority = (
                IssuePriority.MEDIUM
            )

        if self.issue_type is None:
            self.issue_type = (
                IssueType.TASK
            )

        return self

    def is_done(self) -> bool:
        """Check if issue is completed."""

        return self.status in {
            IssueStatus.DONE,
            IssueStatus.CLOSED,
            IssueStatus.RESOLVED,
        }

    def is_blocked(self) -> bool:
        """Check if issue is blocked."""

        return (
            self.status
            == IssueStatus.BLOCKED
            or self.blocked_reason is not None
            or "blocked"
            in [
                label.lower()
                for label in self.labels
            ]
        )

    def is_in_progress(self) -> bool:
        """Check if issue is in progress."""

        return (
            self.status
            == IssueStatus.IN_PROGRESS
        )

    def is_stagnant(
        self,
        threshold_hours: int = 24,
    ) -> bool:
        """Check if issue is stagnant."""

        delta = (
            _utc_now_for(
                self.status_changed_date,
            )
            - self.status_changed_date
        )

        return (
            delta.total_seconds()
            >= threshold_hours * 3600
        )

    def is_overdue(
        self,
        threshold_days: int = 3,
    ) -> bool:
        """Check if issue is overdue."""

        delta = (
            _utc_now_for(
                self.created_date,
            )
            - self.created_date
        )

        return (
            delta.days >= threshold_days
        )

    def age_in_status(self) -> int:
        """Return hours in current status."""

        delta = (
            _utc_now_for(
                self.status_changed_date,
            )
            - self.status_changed_date
        )

        return max(
            int(
                delta.total_seconds()
                // 3600
            ),
            0,
        )


class Sprint(BaseModel):
    """Sprint model."""

    model_config = ConfigDict(
        use_enum_values=False,
    )

    id: str
    name: str
    board_id: str

    start_date: datetime
    end_date: datetime

    state: SprintState

    issues: List[Issue] = Field(
        default_factory=list,
    )

    goal: Optional[str] = None

    def is_active(self) -> bool:
        """Check if sprint is active."""

        return (
            self.state
            == SprintState.ACTIVE
        )

    def days_remaining(self) -> int:
        """Return remaining sprint days."""

        return max(
            (
                self.end_date
                - _utc_now_for(
                    self.end_date,
                )
            ).days,
            0,
        )

    def total_story_points(self) -> int:
        """Total story points."""

        return sum(
            issue.story_points
            for issue in self.issues
        )

    def completed_story_points(self) -> int:
        """Completed story points."""

        return sum(
            issue.story_points
            for issue in self.issues
            if issue.is_done()
        )

    def in_progress_story_points(self) -> int:
        """In-progress story points."""

        return sum(
            issue.story_points
            for issue in self.issues
            if (
                issue.status
                == IssueStatus.IN_PROGRESS
            )
        )

    def completion_percentage(self) -> float:
        """Sprint completion percentage."""

        total = self.total_story_points()

        if total == 0:
            return 0.0

        return (
            self.completed_story_points()
            / total
        ) * 100

    def get_blocked_issues(
        self,
    ) -> List[Issue]:
        """Return blocked issues."""

        return [
            issue
            for issue in self.issues
            if issue.is_blocked()
        ]

    def get_in_progress_issues(
        self,
    ) -> List[Issue]:
        """Return in-progress issues."""

        return [
            issue
            for issue in self.issues
            if (
                issue.status
                == IssueStatus.IN_PROGRESS
            )
        ]

    def get_done_issues(
        self,
    ) -> List[Issue]:
        """Return completed issues."""

        return [
            issue
            for issue in self.issues
            if issue.is_done()
        ]

    def get_todo_issues(
        self,
    ) -> List[Issue]:
        """Return todo issues."""

        return [
            issue
            for issue in self.issues
            if (
                issue.status
                == IssueStatus.TODO
            )
        ]

class SprintHealth(BaseModel):
    """Sprint health metrics."""

    model_config = ConfigDict(
        use_enum_values=False,
    )

    sprint_id: str
    board_id: str

    health_score: int
    completion_percentage: float

    classification: str = "Yellow"

    velocity_trend: float = 0.0

    blocked_issues_count: int = 0
    stagnant_issues_count: int = 0
    overdue_issues_count: int = 0
    unassigned_issues_count: int = 0

    team_workload_balance: float = 1.0
    scope_creep_percentage: float = 0.0

    spillover_risk: str = "Low"
    completion_probability: float = 0.0

    @model_validator(mode="after")
    def normalize_classification(self):
        """Normalize health classification."""

        self.classification = str(
            self.classification,
        ).title()

        return self

    def is_healthy(self) -> bool:
        """Return True if sprint is healthy."""

        return (
            self.classification
            == HealthStatus.GREEN.value
        )

    def is_at_risk(self) -> bool:
        """Return True if sprint is unhealthy."""

        return (
            self.classification
            == HealthStatus.RED.value
        )

    def is_critical(self) -> bool:
        """Return True if sprint health is critical."""

        return (
            self.classification
            == HealthStatus.RED.value
        )
