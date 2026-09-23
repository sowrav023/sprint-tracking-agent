# AI Intelligence Layer - Integration Checklist

## Pre-Integration Verification

- [x] All AI modules compile without errors
- [x] All imports work correctly
- [x] 40+ integration tests pass
- [x] Documentation complete
- [x] Examples provided
- [x] Type hints validated

## Integration Steps

### Step 1: Import AI Engine into Main

**File:** `src/main.py`

```python
# Add import at top
from src.ai_intelligence import AIIntelligenceEngine

# In main() function, after creating/loading sprint:
ai_engine = AIIntelligenceEngine(
    state_manager=state_manager,
    historical_velocity=historical_velocity  # Optional
)

report = ai_engine.generate_report(sprint)

# Use report in existing outputs
print(f"Risk Level: {report.context_analysis.risk_profile.overall_risk_level}")
```

**Checklist:**
- [ ] Import AIIntelligenceEngine
- [ ] Initialize with state_manager
- [ ] Call generate_report()
- [ ] Verify report is generated
- [ ] Test with sample sprint

### Step 2: Add to AlertEngine

**File:** `src/alerts/alert_engine.py`

```python
# Option 1: Use AI insights to enhance alerts
from src.ai_intelligence import AIIntelligenceEngine

def generate_alerts_with_ai(self, sprint, ai_report):
    """Enhanced alerts using AI insights."""
    alerts = []
    
    # Existing alerts
    alerts.extend(self._generate_blocker_alerts(sprint))
    
    # AI-powered alerts
    if ai_report.context_analysis.risk_profile.overall_risk_level.value == "CRITICAL":
        alerts.append(
            Alert(
                alert_type=AlertType.HIGH_RISK,
                severity=AlertSeverity.CRITICAL,
                message=f"Sprint at critical risk: {ai_report.executive_summary}",
                recommended_action="Review AI recommendations immediately",
            )
        )
    
    return alerts
```

**Checklist:**
- [ ] Import AIIntelligenceEngine in alert_engine.py
- [ ] Create ai_report parameter
- [ ] Add AI-based alert generation
- [ ] Map AI risk levels to alert severities
- [ ] Test alert generation

### Step 3: Add to ReportGenerator

**File:** `src/reporting/report_generator.py`

```python
# Add AI intelligence section to reports
from src.ai_intelligence import AIIntelligenceEngine

def generate_report(self, sprint, ai_report=None):
    """Generate report with optional AI insights."""
    
    # Existing report sections
    report = self._generate_existing_report(sprint)
    
    # Add AI section if available
    if ai_report:
        report["ai_intelligence"] = {
            "risk_profile": ai_report.context_analysis.risk_profile.model_dump(),
            "predictions": [p.model_dump() for p in ai_report.predictions],
            "action_plan": ai_report.action_plan.model_dump(),
            "executive_summary": ai_report.executive_summary,
        }
    
    return report
```

**Checklist:**
- [ ] Add ai_report parameter to report generation
- [ ] Include risk profile in report
- [ ] Include predictions
- [ ] Include action plan
- [ ] Include executive summary
- [ ] Test report generation

### Step 4: Add to Slack Integration

**File:** `src/slack_integration/slack_client.py` or `slack_integration.py`

```python
def post_ai_intelligence_message(self, ai_report):
    """Post AI insights to Slack."""
    
    risk = ai_report.context_analysis.risk_profile
    
    message = f"""
🤖 *AI Sprint Intelligence*
Risk: {risk.overall_risk_level.value} (Score: {risk.risk_score:.0f}/100)
Actions: {len(ai_report.action_plan.immediate_actions)} critical

Summary: {ai_report.executive_summary[:200]}...

Recommendations:
"""
    
    for action in ai_report.action_plan.immediate_actions[:3]:
        message += f"• {action.action}\n"
    
    self.send_message(message)
```

**Checklist:**
- [ ] Create AI message format
- [ ] Include risk summary
- [ ] Include action items
- [ ] Include executive summary
- [ ] Test message posting

### Step 5: Set Up Persistence

**File:** `src/ai_intelligence/persistence.py` (NEW)

```python
import json
from pathlib import Path

class AICalibrationManager:
    """Manages AI model calibration persistence."""
    
    def __init__(self, calibration_path: str):
        self.path = Path(calibration_path)
        self.path.mkdir(parents=True, exist_ok=True)
    
    def save_calibration(self, sprint_id: str, calibration_data: dict):
        """Save calibration data."""
        file = self.path / f"calibration_{sprint_id}.json"
        with open(file, "w") as f:
            json.dump(calibration_data, f, indent=2, default=str)
    
    def load_calibration(self, sprint_id: str) -> dict:
        """Load calibration data."""
        file = self.path / f"calibration_{sprint_id}.json"
        if file.exists():
            with open(file) as f:
                return json.load(f)
        return {}
```

**Checklist:**
- [ ] Create persistence module
- [ ] Implement save_calibration()
- [ ] Implement load_calibration()
- [ ] Test persistence
- [ ] Verify data recovery

### Step 6: Wire into Main Workflow

**File:** `src/main.py`

```python
def main():
    # ... existing code ...
    
    # Initialize state manager and AI engine
    state_manager = SprintStateManager(state_storage_path=config.STATE_PATH)
    ai_engine = AIIntelligenceEngine(
        state_manager=state_manager,
        historical_velocity=config.HISTORICAL_VELOCITY,
    )
    
    # Load previous calibration
    calibration = load_calibration()  # Your logic
    if calibration:
        ai_engine.set_model_calibration(calibration)
    
    # Generate sprint analysis
    sprint = state_manager.load_sprint_state(sprint_id, board_id)
    ai_report = ai_engine.generate_report(sprint)
    
    # Generate existing outputs
    summary = analyzer.generate_summary(sprint_data, issues)
    alerts = alert_engine.generate_alerts(sprint)
    
    # Use AI insights
    print_ai_intelligence(ai_report)
    
    # Post to Slack if configured
    if config.SLACK_ENABLED:
        slack_client.post_ai_intelligence_message(ai_report)
    
    # Save calibration for next run
    calibration = ai_engine.get_model_calibration()
    save_calibration(calibration)  # Your logic
```

**Checklist:**
- [ ] Initialize AIIntelligenceEngine
- [ ] Load previous calibration
- [ ] Generate AI report
- [ ] Use AI insights in outputs
- [ ] Save calibration
- [ ] Test full workflow

## Testing Checklist

### Unit Tests
- [ ] Test analytics aggregation
- [ ] Test contextual reasoning
- [ ] Test predictions
- [ ] Test adaptive learning
- [ ] Test decision engine

### Integration Tests
- [ ] Test full pipeline
- [ ] Test with existing alerts
- [ ] Test with existing reports
- [ ] Test Slack messaging
- [ ] Test persistence

### End-to-End Tests
- [ ] Run full workflow
- [ ] Verify all outputs
- [ ] Check performance
- [ ] Validate calibration loading
- [ ] Test error handling

## Configuration Checklist

### Environment Variables
```bash
# Add to .env or config
AI_ENABLED=true
AI_HISTORICAL_VELOCITY=25.0
AI_CALIBRATION_PATH=./state/calibration
AI_LOG_LEVEL=INFO
```

**Checklist:**
- [ ] Add configuration variables
- [ ] Load in config.py
- [ ] Validate configuration
- [ ] Document requirements

### Persistence Setup
```python
# Ensure these paths exist
config.STATE_PATH           # For state files
config.AI_CALIBRATION_PATH  # For model calibration
```

**Checklist:**
- [ ] Create state directory
- [ ] Create calibration directory
- [ ] Set proper permissions
- [ ] Test read/write access

## Deployment Checklist

### Pre-Deployment
- [ ] All tests pass
- [ ] Code reviewed
- [ ] Documentation updated
- [ ] Performance tested
- [ ] Error handling verified

### Deployment
- [ ] Deploy code
- [ ] Update configuration
- [ ] Create directories
- [ ] Start service
- [ ] Verify AI engine initialization

### Post-Deployment
- [ ] Monitor logs
- [ ] Check report generation
- [ ] Verify Slack messages
- [ ] Confirm calibration saving
- [ ] Check for errors

## Rollback Checklist

If issues occur:
- [ ] Stop AI engine (set AI_ENABLED=false)
- [ ] Existing system continues working
- [ ] Remove AI-specific configuration
- [ ] Clear calibration files if needed
- [ ] Restart service

## Success Criteria

✓ AI Intelligence Engine initializes without errors
✓ Reports generate within 500ms
✓ Risk assessments are generated
✓ Predictions are made
✓ Recommendations are prioritized
✓ Slack messages post successfully
✓ Calibration data persists
✓ No errors in logs
✓ All tests pass
✓ Performance metrics acceptable

## Monitoring

### Metrics to Track
- [ ] Report generation time (target: <500ms)
- [ ] Prediction accuracy (track over time)
- [ ] Risk assessment stability
- [ ] Recommendation adoption rate
- [ ] System resource usage

### Logs to Monitor
- [ ] AI engine initialization
- [ ] Report generation
- [ ] Prediction accuracy
- [ ] Learning events
- [ ] Error conditions

### Regular Reviews
- [ ] Weekly accuracy reports
- [ ] Monthly model calibration review
- [ ] Quarterly recommendation effectiveness
- [ ] Annual architecture review

## Support Resources

**Documentation:**
- AI_INTELLIGENCE_GUIDE.md - Full reference
- AI_QUICK_START.md - Quick reference
- integration_example.py - Usage examples

**Code:**
- All modules have docstrings
- Type hints for IDE support
- Inline comments for complex logic

**Tests:**
- 40+ integration tests
- Usage examples in tests
- Common patterns shown

## Quick Reference

### Enable AI Intelligence
```python
from src.ai_intelligence import AIIntelligenceEngine

ai_engine = AIIntelligenceEngine(state_manager)
report = ai_engine.generate_report(sprint)
```

### Get Risk Assessment
```python
risk = report.context_analysis.risk_profile
print(f"Level: {risk.overall_risk_level.value}")
```

### Get Recommendations
```python
for action in report.action_plan.immediate_actions:
    print(f"{action.action} - {action.rationale}")
```

### Export Report
```python
from src.ai_intelligence.integration_example import export_intelligence_report

md = export_intelligence_report(report, format="markdown")
```

### Learn from Outcomes
```python
ai_engine.learner.learn_from_outcome(prediction, actual_value)
```

## Questions?

Refer to:
1. AI_INTELLIGENCE_GUIDE.md for detailed documentation
2. integration_example.py for real-world examples
3. test_ai_intelligence_integration.py for usage patterns
4. Code docstrings for API details

---

**Status:** Ready for integration
**Estimated Time:** 2-4 hours
**Complexity:** Medium
**Risk Level:** Low (non-invasive, can be disabled)
