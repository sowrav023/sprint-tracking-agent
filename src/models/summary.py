"""Daily summary data model."""

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field


class DailySummary(BaseModel):
    """Daily standup summary model."""

    sprint_id: str = Field(..., description="Sprint ID")
    board_id: str = Field(..., description="Board ID")
    sprint_name: str = Field(..., description="Sprint name")
    generated_at: datetime = Field(default_factory=datetime.utcnow, description="Generation timestamp")
    health_score: int = Field(..., ge=0, le=100, description="Sprint health score")
    health_classification: str = Field(..., description="Health classification")
    completion_percentage: float = Field(..., ge=0, le=100, description="Completion percentage")
    completed_today: List[str] = Field(default_factory=list, description="Issues completed today")
    in_progress: List[str] = Field(default_factory=list, description="Issues in progress")
    blockers: List[str] = Field(default_factory=list, description="Blocked issues")
    stale_issues: List[str] = Field(default_factory=list, description="Stale issues")
    overloaded_engineers: List[str] = Field(default_factory=list, description="Overloaded team members")
    top_risks: List[str] = Field(default_factory=list, description="Top 3 risks")
    at_risk_issues: List[str] = Field(default_factory=list, description="At-risk issues")
    recommended_focus: List[str] = Field(default_factory=list, description="Recommended focus areas")
    completion_probability: float = Field(default=0.0, ge=0, le=100, description="Completion probability")
    spillover_risk: str = Field(default="Low", description="Spillover risk level")
    jira_board_url: Optional[str] = Field(default=None, description="Link to Jira sprint board")
    metrics: dict = Field(default_factory=dict, description="Additional metrics")
    comment_findings: List[dict] = Field(
        default_factory=list,
        description="Blockers, risks, dependencies and action items detected in Jira comments",
    )


class Retrospective(BaseModel):
    """Sprint retrospective report model."""

    sprint_id: str = Field(..., description="Sprint ID")
    board_id: str = Field(..., description="Board ID")
    sprint_name: str = Field(..., description="Sprint name")
    generated_at: datetime = Field(default_factory=datetime.utcnow, description="Generation timestamp")
    planned_story_points: int = Field(..., description="Planned story points")
    delivered_story_points: int = Field(..., description="Delivered story points")
    completion_rate: float = Field(..., ge=0, le=100, description="Completion rate %")
    velocity: float = Field(..., description="Sprint velocity")
    spillover_issues: List[str] = Field(default_factory=list, description="Spillover issues")
    spillover_story_points: int = Field(default=0, description="Spillover story points")
    bottleneck_issues: List[str] = Field(default_factory=list, description="Top bottleneck issues")
    common_blockers: List[str] = Field(default_factory=list, description="Common blocker reasons")
    team_execution_trends: dict = Field(default_factory=dict, description="Team execution trends")
    action_items: List[str] = Field(default_factory=list, description="Action items for next sprint")
    comparison_to_previous: dict = Field(default_factory=dict, description="Comparison to previous sprints")
