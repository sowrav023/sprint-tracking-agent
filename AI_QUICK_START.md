# AI Intelligence Layer - Quick Start Guide

## 30-Second Overview

A 5-layer AI system built on top of your existing analysis modules. It aggregates all existing analysis, applies advanced reasoning, makes predictions, learns from outcomes, and generates recommendations.

**Build Status:** ✅ Production Ready

## Installation

Already installed! The AI layer is in `src/ai_intelligence/`.

```bash
# Verify installation
python -c "from src.ai_intelligence import AIIntelligenceEngine; print('OK')"
```

## Quickest Start

```python
from src.state_manager import SprintStateManager
from src.ai_intelligence import AIIntelligenceEngine

# Setup
state_manager = SprintStateManager(state_storage_path="./state")
ai_engine = AIIntelligenceEngine(state_manager, historical_velocity=25.0)

# Generate report
report = ai_engine.generate_report(sprint)

# Get insights
print(f"Risk: {report.context_analysis.risk_profile.overall_risk_level.value}")
print(f"Actions: {len(report.action_plan.immediate_actions)} urgent items")
print(f"Summary: {report.executive_summary}")
```

## What You Get

### 1. Risk Assessment
```python
risk = report.context_analysis.risk_profile
print(f"Level: {risk.overall_risk_level}")      # CRITICAL/HIGH/MEDIUM/LOW
print(f"Score: {risk.risk_score}")              # 0-100
print(f"Factors: {risk.primary_risk_factors}")  # Top 3 risks
```

### 2. Trend Analysis
```python
trends = report.context_analysis.trend_analysis
print(f"Momentum: {trends.overall_momentum.value}")        # IMPROVING/STABLE/DEGRADING
print(f"Velocity: {trends.velocity_trend.value}")          # Trend direction
print(f"Completion: {trends.completion_trend.value}")      # Progress trend
```

### 3. Predictions
```python
for pred in report.predictions:
    print(f"{pred.prediction_type}: {pred.prediction_value}")
    print(f"  Confidence: {pred.confidence:.0%}")
    print(f"  Reasoning: {pred.reasoning}")
```

### 4. Scenarios
```python
for scenario in report.scenarios:
    print(f"{scenario.scenario_name} ({scenario.probability:.0%})")
    print(f"  Timeline: +{scenario.timeline_impact_days} days")
    print(f"  Outcome: {scenario.expected_outcome}")
```

### 5. Action Plan
```python
plan = report.action_plan
print(f"Immediate: {len(plan.immediate_actions)} critical")
print(f"Short-term: {len(plan.short_term_actions)} items")
print(f"Preventive: {len(plan.preventive_actions)} items")

for action in plan.immediate_actions:
    print(f"  - {action.action}")
    print(f"    Impact: {action.expected_impact}")
```

### 6. Executive Summary
```python
print(report.executive_summary)  # Full narrative in one line
```

## 5 Layers Explained

### Layer 1: Data Aggregation
Pulls data from all existing analysis modules into one place.

### Layer 2: Reasoning
Identifies patterns, synthesizes risk from multiple signals.

### Layer 3: Prediction
Makes forecasts: will sprint succeed? How many issues spillover?

### Layer 4: Learning
Tracks accuracy, improves predictions over time.

### Layer 5: Decisions
Converts insights into prioritized recommendations.

## Common Tasks

### Detect Critical Issues
```python
risk = report.context_analysis.risk_profile
if risk.overall_risk_level.value in ["CRITICAL", "HIGH"]:
    for factor in risk.primary_risk_factors:
        print(f"Alert: {factor}")
```

### Get Actionable Items
```python
for action in report.action_plan.immediate_actions:
    if action.priority <= 2:  # Critical and high
        print(f"DO NOW: {action.action}")
        print(f"Why: {action.rationale}")
```

### Export Reports
```python
from src.ai_intelligence.integration_example import export_intelligence_report

# Markdown for documentation
md = export_intelligence_report(report, format="markdown")

# JSON for APIs
json = export_intelligence_report(report, format="json")

# Plain text summary
summary = export_intelligence_report(report, format="summary")
```

### Learn from Outcomes
```python
# At sprint end
learner = ai_engine.learner
for pred in report.predictions:
    actual = get_actual_value(pred.prediction_type)  # Your logic
    learner.learn_from_outcome(pred, actual)

# Models improve over time!
accuracy = learner.get_accuracy_report()
print(f"Accuracy: {accuracy['overall_accuracy']:.0%}")
```

## Configuration

### Historical Velocity
```python
# For velocity-based predictions
ai_engine = AIIntelligenceEngine(
    state_manager=state_manager,
    historical_velocity=25.0  # Story points per sprint
)
```

### Model Calibration
```python
# Load previous calibration (models continue learning)
calibration = load_saved_calibration()  # Your persistence
ai_engine.set_model_calibration(calibration)

# Or start fresh - models will be calibrated as predictions are made
```

## Integration With Existing System

The AI layer works alongside existing components:

```python
from src.ai_intelligence.integration_example import integrate_ai_with_existing_system

# Get both AI insights AND existing system outputs
combined = integrate_ai_with_existing_system(
    sprint=sprint,
    state_manager=state_manager
)

ai_insights = combined["ai_intelligence"]
existing_alerts = combined["existing_system"]["alerts"]

# Use both!
print(f"AI Risk Level: {ai_insights['risk_profile']['overall_risk_level']}")
print(f"Existing Alerts: {len(existing_alerts)}")
```

## File Structure

```
src/ai_intelligence/
├── models.py                   # Data models
├── analytics_aggregator.py     # Layer 1
├── contextual_reasoning.py     # Layer 2
├── predictive_models.py        # Layer 3
├── adaptive_learner.py         # Layer 4
├── decision_engine.py          # Layer 5
├── core_engine.py              # Orchestrator
└── integration_example.py      # Usage examples
```

## Documentation

- **AI_INTELLIGENCE_GUIDE.md** - Complete reference (600+ lines)
- **integration_example.py** - Real usage patterns
- **test_ai_intelligence_integration.py** - 40+ test examples

## Limitations

1. More accurate with 3+ sprints of history
2. Assumes stable team composition
3. Cannot predict external factors (infra outages)
4. Accuracy depends on issue tracking quality

## Troubleshooting

### Import Error
```python
# Make sure you're in project root
from src.ai_intelligence import AIIntelligenceEngine
```

### No Analysis Results
```python
# Provide sprint with populated issues
sprint.issues = [issue1, issue2, ...]
sprint.days_remaining = 3
report = ai_engine.generate_report(sprint)
```

### Low Confidence Scores
```python
# More historical data improves confidence
# Generate reports for several sprints, model will calibrate
accuracy = ai_engine.learner.get_accuracy_report()
```

## Next Steps

1. ✅ AI layer is ready
2. ⬜ Integrate into main.py workflow
3. ⬜ Persist calibration data
4. ⬜ Add Slack notifications
5. ⬜ Build dashboard

## Need Help?

1. Check `AI_INTELLIGENCE_GUIDE.md` for detailed docs
2. See `integration_example.py` for usage patterns
3. Look at `test_ai_intelligence_integration.py` for examples
4. Review docstrings in each module

## Quick Reference

```python
# Initialization
ai_engine = AIIntelligenceEngine(state_manager, historical_velocity=25.0)

# Generate report
report = ai_engine.generate_report(sprint)

# Access key outputs
risk_level = report.context_analysis.risk_profile.overall_risk_level.value
predictions = report.predictions
recommendations = report.action_plan.immediate_actions
summary = report.executive_summary

# Learn from outcomes
ai_engine.learner.learn_from_outcome(prediction, actual_value)

# Export
from src.ai_intelligence.integration_example import export_intelligence_report
markdown = export_intelligence_report(report, format="markdown")
```

That's it! You're ready to use the AI Intelligence Layer. 🚀
