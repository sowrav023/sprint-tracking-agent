"""Alert data model."""

from datetime import datetime, timezone
from enum import Enum
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field


class AlertType(str, Enum):
    """Alert type enumeration."""

    BLOCKED_ISSUE = "BLOCKED_ISSUE"
    HEALTH_DEGRADATION = "HEALTH_DEGRADATION"
    COMPLETION_PROBABILITY_LOW = "COMPLETION_PROBABILITY_LOW"
    SCOPE_CREEP = "SCOPE_CREEP"
    UNASSIGNED_CRITICAL = "UNASSIGNED_CRITICAL"
    STAGNANT_ISSUE = "STAGNANT_ISSUE"
    BLOCKER_RESOLVED = "BLOCKER_RESOLVED"
    HEALTH_IMPROVED = "HEALTH_IMPROVED"


class AlertSeverity(str, Enum):
    """Alert severity enumeration."""

    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"
    CRITICAL = "Critical"


class Alert(BaseModel):
    """Alert model."""

    alert_id: str = Field(..., description="Unique alert ID")
    sprint_id: str = Field(..., description="Sprint ID")
    board_id: str = Field(..., description="Board ID")
    alert_type: AlertType = Field(..., description="Alert type")
    severity: AlertSeverity = Field(..., description="Alert severity")
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc),description="Alert timestamp",)
    issue_key: Optional[str] = Field(default=None, description="Related issue key")
    message: str = Field(..., description="Alert message")
    recommended_action: str = Field(..., description="Recommended action")
    owner: Optional[str] = Field(default=None, description="Issue owner/assignee")
    affected_issues: List[str] = Field(default_factory=list, description="Affected issue keys")
    context: dict = Field(default_factory=dict, description="Additional context")
    resolved: bool = Field(default=False, description="Whether alert is resolved")
    resolved_at: Optional[datetime] = Field(default=None, description="Resolution timestamp")

    model_config = ConfigDict(use_enum_values=False)

    def is_critical(self) -> bool:
        """Check if alert is critical."""
        return self.severity == AlertSeverity.CRITICAL

    def is_high_priority(self) -> bool:
        """Check if alert is high priority."""
        return self.severity in [
            AlertSeverity.CRITICAL,
            AlertSeverity.HIGH,
        ]

    def age_in_hours(self) -> int:
        """Get alert age in hours."""

        now = datetime.now(timezone.utc)

        if self.timestamp.tzinfo is None:
            now = now.replace(tzinfo=None)

        delta = now - self.timestamp
        return int(delta.total_seconds() / 3600)

    def is_recent(self, threshold_hours: int = 4) -> bool:
        """Check if alert is recent."""
        return self.age_in_hours() <= threshold_hours