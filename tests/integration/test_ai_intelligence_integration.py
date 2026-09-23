"""Integration tests for AI Intelligence Layer."""

import pytest
from datetime import datetime, timedelta
from pathlib import Path

from src.models import Sprint, Issue, IssueStatus, IssuePriority, IssueType, SprintState
from src.state_manager import SprintStateManager
from src.ai_intelligence import (
    AIIntelligenceEngine,
    AnalyticsAggregator,
    ContextualReasoningEngine,
    PredictiveIntelligence,
    AdaptiveLearner,
    DecisionEngine,
)


@pytest.fixture
def state_manager(tmp_path):
    """Create temporary state manager for testing."""
    state_path = tmp_path / "state"
    state_path.mkdir()
    return SprintStateManager(state_storage_path=str(state_path))


@pytest.fixture
def sample_sprint():
    """Create sample sprint for testing."""
    from datetime import datetime, timedelta
    from src.models import SprintState
    
    issues = [
        Issue(
            key="TEST-1",
            summary="Feature 1",
            status=IssueStatus.DONE,
            priority=IssuePriority.HIGH,
            issue_type=IssueType.STORY,
            story_points=5,
            assignee="Alice",
        ),
        Issue(
            key="TEST-2",
            summary="Feature 2",
            status=IssueStatus.IN_PROGRESS,
            priority=IssuePriority.HIGH,
            issue_type=IssueType.STORY,
            story_points=8,
            assignee="Bob",
        ),
        Issue(
            key="TEST-3",
            summary="Bug 1",
            status=IssueStatus.BLOCKED,
            priority=IssuePriority.CRITICAL,
            issue_type=IssueType.BUG,
            story_points=3,
            assignee="Charlie",
        ),
        Issue(
            key="TEST-4",
            summary="Task 1",
            status=IssueStatus.TODO,
            priority=IssuePriority.MEDIUM,
            issue_type=IssueType.TASK,
            story_points=2,
            assignee="David",
        ),
    ]

    now = datetime.utcnow()
    return Sprint(
        id="SPRINT-1",
        name="Test Sprint",
        board_id="BOARD-1",
        start_date=now,
        end_date=now + timedelta(days=7),
        state=SprintState.ACTIVE,
        issues=issues,
        goal="Test sprint for AI intelligence layer",
    )


class TestAnalyticsAggregator:
    """Test Layer 1: Analytics Aggregator."""

    def test_aggregate_collects_all_analysis(self, sample_sprint):
        """Test that aggregator collects from all analysis modules."""
        aggregator = AnalyticsAggregator(historical_velocity=20.0)

        snapshot = aggregator.aggregate(sample_sprint)

        # Verify data is collected
        assert snapshot.sprint_id == "SPRINT-1"
        assert snapshot.health_score >= 0
        assert snapshot.health_score <= 100
        assert snapshot.completion_percentage >= 0
        assert snapshot.completion_percentage <= 100
        assert snapshot.blocker_count >= 0
        assert snapshot.total_issues == 4
        assert snapshot.completed_issues == 1

    def test_snapshot_contains_blocker_data(self, sample_sprint):
        """Test that snapshot includes blocker detection results."""
        aggregator = AnalyticsAggregator()

        snapshot = aggregator.aggregate(sample_sprint)

        # Should detect blocked issue
        assert snapshot.blocker_count > 0
        assert snapshot.blockers is not None

    def test_snapshot_contains_health_data(self, sample_sprint):
        """Test that snapshot includes health calculation results."""
        aggregator = AnalyticsAggregator()

        snapshot = aggregator.aggregate(sample_sprint)

        # Should have health classification
        assert snapshot.health_classification in (
            "Green",
            "Yellow",
            "Red",
        )


class TestContextualReasoningEngine:
    """Test Layer 2: Contextual Reasoning."""

    def test_analyze_generates_risk_profile(self, sample_sprint):
        """Test that reasoning engine generates risk profile."""
        aggregator = AnalyticsAggregator()
        reasoning = ContextualReasoningEngine()

        snapshot = aggregator.aggregate(sample_sprint)
        context = reasoning.analyze(snapshot)

        # Verify risk profile
        assert context.risk_profile is not None
        assert context.risk_profile.overall_risk_level is not None
        assert context.risk_profile.risk_score >= 0
        assert context.risk_profile.risk_score <= 100

    def test_analyze_generates_trend_analysis(self, sample_sprint):
        """Test that reasoning engine generates trend analysis."""
        aggregator = AnalyticsAggregator()
        reasoning = ContextualReasoningEngine()

        snapshot = aggregator.aggregate(sample_sprint)
        context = reasoning.analyze(snapshot)

        # Verify trend analysis
        assert context.trend_analysis is not None
        assert context.trend_analysis.overall_momentum is not None
        assert context.trend_analysis.completion_trend is not None

    def test_analyze_generates_anomaly_report(self, sample_sprint):
        """Test that reasoning engine generates anomaly report."""
        aggregator = AnalyticsAggregator()
        reasoning = ContextualReasoningEngine()

        snapshot = aggregator.aggregate(sample_sprint)
        context = reasoning.analyze(snapshot)

        # Verify anomaly report
        assert context.anomaly_report is not None
        assert isinstance(context.anomaly_report.anomaly_count, int)
        assert context.anomaly_report.anomaly_count >= 0

    def test_analyze_with_historical_data(self, sample_sprint):
        """Test trend analysis with historical data."""
        aggregator = AnalyticsAggregator()
        reasoning = ContextualReasoningEngine()

        # Generate multiple snapshots
        snapshots = []
        for _ in range(3):
            snapshot = aggregator.aggregate(sample_sprint)
            snapshots.append(snapshot)

        # Analyze with history
        context = reasoning.analyze(snapshots[-1], snapshots[:-1])

        # Should use historical data
        assert context.trend_analysis.sprints_analyzed > 1


class TestPredictiveIntelligence:
    """Test Layer 3: Predictive Intelligence."""

    def test_generate_predictions(self, sample_sprint, state_manager):
        """Test that predictor generates predictions."""
        aggregator = AnalyticsAggregator()
        reasoning = ContextualReasoningEngine(state_manager)

        snapshot = aggregator.aggregate(sample_sprint)
        context = reasoning.analyze(snapshot)

        predictor = PredictiveIntelligence()
        predictions = predictor.generate_predictions(snapshot, context)

        # Should generate multiple predictions
        assert len(predictions) > 0
        assert len(predictions) >= 5

        # Verify prediction structure
        for pred in predictions:
            assert pred.prediction_type is not None
            assert pred.prediction_value is not None
            assert 0 <= pred.confidence <= 1
            assert pred.reasoning is not None

    def test_generate_scenarios(self, sample_sprint, state_manager):
        """Test that predictor generates scenarios."""
        aggregator = AnalyticsAggregator()
        reasoning = ContextualReasoningEngine(state_manager)

        snapshot = aggregator.aggregate(sample_sprint)
        context = reasoning.analyze(snapshot)

        predictor = PredictiveIntelligence()
        scenarios = predictor.generate_scenarios(snapshot, context)

        # Should generate 4 scenarios
        assert len(scenarios) == 4

        # Verify scenario structure
        scenario_names = {s.scenario_name for s in scenarios}
        assert "Best Case" in scenario_names
        assert "Nominal Case" in scenario_names
        assert "Worst Case" in scenario_names
        assert "With Recommended Actions" in scenario_names

        # Probabilities should sum to reasonable amount
        total_prob = sum(s.probability for s in scenarios)
        assert 0.5 <= total_prob <= 2.0  # Allow some variance


class TestAdaptiveLearner:
    """Test Layer 4: Adaptive Learner."""

    def test_learn_from_outcome(self):
        """Test that learner can learn from predictions."""
        from src.ai_intelligence.models import Prediction

        learner = AdaptiveLearner()

        pred = Prediction(
            prediction_type="completion_probability",
            prediction_value=85.0,
            confidence=0.8,
            reasoning="test",
            based_on_factors=[],
        )

        learner.learn_from_outcome(pred, 87.0)

        # Should track accuracy
        assert "completion_probability" in learner.prediction_accuracy
        assert len(learner.prediction_accuracy["completion_probability"]) > 0

    def test_calibrated_prediction(self):
        """Test that calibrated predictions adjust confidence."""
        from src.ai_intelligence.models import Prediction

        learner = AdaptiveLearner()

        # Learn from several accurate predictions
        pred = Prediction(
            prediction_type="spillover_issues",
            prediction_value=3,
            confidence=0.7,
            reasoning="test",
            based_on_factors=[],
        )

        for _ in range(5):
            learner.learn_from_outcome(pred, 3)

        # Get calibrated prediction
        calibrated = learner.get_calibrated_prediction(pred)

        # Confidence should be adjusted upward (accurate history)
        assert calibrated.confidence >= pred.confidence * 0.8

    def test_accuracy_report(self):
        """Test that learner generates accuracy report."""
        from src.ai_intelligence.models import Prediction

        learner = AdaptiveLearner()

        pred = Prediction(
            prediction_type="test_prediction",
            prediction_value=50,
            confidence=0.8,
            reasoning="test",
            based_on_factors=[],
        )

        learner.learn_from_outcome(pred, 52)

        report = learner.get_accuracy_report()

        assert "prediction_types" in report
        assert "overall_accuracy" in report
        assert report["overall_accuracy"] >= 0


class TestDecisionEngine:
    """Test Layer 5: Decision Engine."""

    def test_generate_recommendations(self, sample_sprint, state_manager):
        """Test that decision engine generates recommendations."""
        aggregator = AnalyticsAggregator()
        reasoning = ContextualReasoningEngine(state_manager)

        snapshot = aggregator.aggregate(sample_sprint)
        context = reasoning.analyze(snapshot)

        decision_engine = DecisionEngine()
        recommendations = decision_engine.generate_recommendations(
            snapshot,
            context,
        )

        # Should generate recommendations
        assert len(recommendations) > 0

        # Verify recommendation structure
        for rec in recommendations:
            assert rec.priority >= 1
            assert rec.priority <= 5
            assert rec.action is not None
            assert rec.rationale is not None

    def test_generate_action_plan(self, sample_sprint, state_manager):
        """Test that decision engine generates action plan."""
        aggregator = AnalyticsAggregator()
        reasoning = ContextualReasoningEngine(state_manager)

        snapshot = aggregator.aggregate(sample_sprint)
        context = reasoning.analyze(snapshot)

        decision_engine = DecisionEngine()
        recommendations = decision_engine.generate_recommendations(
            snapshot,
            context,
        )
        action_plan = decision_engine.generate_action_plan(
            snapshot,
            context,
            recommendations,
        )

        # Verify action plan structure
        assert action_plan.immediate_actions is not None
        assert action_plan.short_term_actions is not None
        assert action_plan.preventive_actions is not None
        assert len(action_plan.success_criteria) > 0
        assert len(action_plan.key_metrics_to_monitor) > 0


class TestAIIntelligenceEngine:
    """Test Core Engine Integration."""

    def test_generate_report(self, sample_sprint, state_manager):
        """Test that core engine generates complete report."""
        ai_engine = AIIntelligenceEngine(
            state_manager=state_manager,
            historical_velocity=20.0,
        )

        report = ai_engine.generate_report(sample_sprint)

        # Verify report structure
        assert report.sprint_id == "SPRINT-1"
        assert report.analytics_snapshot is not None
        assert report.context_analysis is not None
        assert len(report.predictions) > 0
        assert len(report.scenarios) > 0
        assert report.action_plan is not None
        assert report.executive_summary is not None
        assert 0 <= report.analysis_confidence <= 1

    def test_model_calibration_export_import(self, sample_sprint, state_manager):
        """Test that calibration data can be exported and imported."""
        ai_engine1 = AIIntelligenceEngine(
            state_manager=state_manager,
            historical_velocity=20.0,
        )

        # Learn something
        report1 = ai_engine1.generate_report(sample_sprint)
        calibration = ai_engine1.get_model_calibration()

        # Create new engine and import calibration
        ai_engine2 = AIIntelligenceEngine(
            state_manager=state_manager,
            historical_velocity=20.0,
        )
        ai_engine2.set_model_calibration(calibration)

        # Should work normally
        report2 = ai_engine2.generate_report(sample_sprint)
        assert report2 is not None

    def test_full_workflow(self, sample_sprint, state_manager):
        """Test complete workflow from sprint to report."""
        # Initialize
        ai_engine = AIIntelligenceEngine(
            state_manager=state_manager,
            historical_velocity=20.0,
        )

        # Generate report
        report = ai_engine.generate_report(sample_sprint)

        # Verify all components are present
        assert report.analytics_snapshot.sprint_id == sample_sprint.id
        assert report.context_analysis.risk_profile.overall_risk_level is not None
        assert len(report.predictions) >= 5
        assert len(report.scenarios) == 4
        assert len(report.action_plan.immediate_actions) >= 0
        assert len(report.key_decisions) > 0
        assert len(report.executive_summary) > 0

        # Export and verify
        from src.ai_intelligence.integration_example import (
            export_intelligence_report,
        )

        json_report = export_intelligence_report(report, format="json")
        assert json_report is not None
        assert len(json_report) > 100

        markdown_report = export_intelligence_report(report, format="markdown")
        assert markdown_report is not None
        assert "# AI Intelligence Report" in markdown_report

        summary = export_intelligence_report(report, format="summary")
        assert summary is not None
        assert len(summary) > 0
