"""Data models for AI Intelligence Layer."""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class RiskLevel(str, Enum):
    """Risk severity levels."""

    CRITICAL = "CRITICAL"
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"
    MINIMAL = "MINIMAL"


class TrendDirection(str, Enum):
    """Trend direction."""

    IMPROVING = "IMPROVING"
    STABLE = "STABLE"
    DEGRADING = "DEGRADING"


class AnomalyType(str, Enum):
    """Anomaly classification."""

    UNUSUAL_VELOCITY = "UNUSUAL_VELOCITY"
    UNEXPECTED_BLOCKERS = "UNEXPECTED_BLOCKERS"
    TEAM_OVERLOAD = "TEAM_OVERLOAD"
    STAGNATION = "STAGNATION"
    SCOPE_CREEP = "SCOPE_CREEP"
    RESOURCE_DRAIN = "RESOURCE_DRAIN"


class AnalyticsSnapshot(BaseModel):
    """Unified analytics snapshot from all analysis modules."""

    sprint_id: str
    board_id: str
    generated_at: datetime = Field(default_factory=datetime.utcnow)
    
    # From HealthCalculator
    health_score: int = Field(ge=0, le=100)
    health_classification: str
    completion_percentage: float = Field(ge=0, le=100)
    velocity_trend: float
    team_workload_balance: float
    spillover_risk: str
    completion_probability: float = Field(ge=0, le=100)
    
    # From BlockerDetector
    blockers: List[Dict[str, Any]] = Field(default_factory=list)
    blocker_count: int = 0
    stagnant_issues: List[Dict[str, Any]] = Field(default_factory=list)
    stagnant_count: int = 0
    
    # From Forecaster
    predicted_completion_probability: float = Field(ge=0, le=100)
    at_risk_issues: List[Dict[str, Any]] = Field(default_factory=list)
    
    # From RetrospectiveAnalyzer
    bottleneck_issues: List[Dict[str, Any]] = Field(default_factory=list)
    execution_trends: Dict[str, Any] = Field(default_factory=dict)
    
    # State metadata
    days_remaining: int = 0
    planned_story_points: int = 0
    completed_story_points: int = 0
    total_issues: int = 0
    completed_issues: int = 0


class RiskProfile(BaseModel):
    """Risk profile synthesized from multiple signals."""

    sprint_id: str
    analysis_timestamp: datetime = Field(default_factory=datetime.utcnow)
    
    overall_risk_level: RiskLevel
    risk_score: float = Field(ge=0, le=100)
    
    # Component risks
    completion_risk: Dict[str, Any] = Field(default_factory=dict)
    blocker_risk: Dict[str, Any] = Field(default_factory=dict)
    velocity_risk: Dict[str, Any] = Field(default_factory=dict)
    team_capacity_risk: Dict[str, Any] = Field(default_factory=dict)
    execution_risk: Dict[str, Any] = Field(default_factory=dict)
    
    # Risk factors
    primary_risk_factors: List[str] = Field(default_factory=list)
    contributing_factors: List[str] = Field(default_factory=list)
    
    confidence_level: float = Field(ge=0, le=1)


class TrendAnalysis(BaseModel):
    """Trend analysis across multiple dimensions."""

    sprint_id: str
    analysis_timestamp: datetime = Field(default_factory=datetime.utcnow)
    
    velocity_trend: TrendDirection
    velocity_velocity_change: float
    
    blocker_trend: TrendDirection
    blocker_change_count: int
    
    completion_trend: TrendDirection
    completion_pace_change: float
    
    team_workload_trend: TrendDirection
    workload_change_percentage: float
    
    overall_momentum: TrendDirection
    
    # Historical context
    sprints_analyzed: int
    analysis_period_days: int


class AnomalyReport(BaseModel):
    """Detected anomalies in sprint execution."""

    sprint_id: str
    analysis_timestamp: datetime = Field(default_factory=datetime.utcnow)
    
    anomalies_detected: List[Dict[str, Any]] = Field(default_factory=list)
    anomaly_count: int = 0
    
    # Anomaly details
    unusual_patterns: List[str] = Field(default_factory=list)
    deviation_from_baseline: Dict[str, float] = Field(default_factory=dict)
    
    confidence_scores: Dict[str, float] = Field(default_factory=dict)
    
    severity_distribution: Dict[str, int] = Field(default_factory=dict)


class ContextAnalysis(BaseModel):
    """Contextual analysis combining multiple signals."""

    sprint_id: str
    analysis_timestamp: datetime = Field(default_factory=datetime.utcnow)
    
    risk_profile: RiskProfile
    trend_analysis: TrendAnalysis
    anomaly_report: AnomalyReport
    
    narrative: str = ""
    key_insights: List[str] = Field(default_factory=list)
    patterns_identified: List[str] = Field(default_factory=list)


class Prediction(BaseModel):
    """Individual prediction with confidence."""

    prediction_type: str
    prediction_value: Any
    confidence: float = Field(ge=0, le=1)
    reasoning: str
    based_on_factors: List[str] = Field(default_factory=list)


class Scenario(BaseModel):
    """Hypothetical scenario analysis."""

    scenario_name: str
    probability: float = Field(ge=0, le=1)
    expected_outcome: str
    contributing_factors: List[str] = Field(default_factory=list)
    timeline_impact_days: int = 0


class Recommendation(BaseModel):
    """Actionable recommendation."""

    recommendation_id: str
    priority: int = Field(ge=1, le=5)
    category: str
    action: str
    rationale: str
    expected_impact: str
    urgency: str
    target_issues: List[str] = Field(default_factory=list)
    responsible_parties: List[str] = Field(default_factory=list)


class ActionPlan(BaseModel):
    """Synthesized action plan."""

    sprint_id: str
    generated_at: datetime = Field(default_factory=datetime.utcnow)
    
    immediate_actions: List[Recommendation] = Field(default_factory=list)
    short_term_actions: List[Recommendation] = Field(default_factory=list)
    preventive_actions: List[Recommendation] = Field(default_factory=list)
    
    success_criteria: List[str] = Field(default_factory=list)
    key_metrics_to_monitor: List[str] = Field(default_factory=list)


class IntelligenceReport(BaseModel):
    """Comprehensive AI Intelligence Report."""

    sprint_id: str
    board_id: str
    report_timestamp: datetime = Field(default_factory=datetime.utcnow)
    
    # Aggregated data
    analytics_snapshot: AnalyticsSnapshot
    
    # Analysis layers
    context_analysis: ContextAnalysis
    
    # Predictions
    predictions: List[Prediction] = Field(default_factory=list)
    scenarios: List[Scenario] = Field(default_factory=list)
    
    # Decisions
    action_plan: ActionPlan
    
    # Summary
    executive_summary: str
    key_decisions: List[str] = Field(default_factory=list)
    
    # Metadata
    analysis_confidence: float = Field(ge=0, le=1)
    limitations: List[str] = Field(default_factory=list)
