# Sprint Tracking Agent - Component Documentation

## Overview

The Sprint Tracking Agent is a modular Python system composed of six core components that work together to monitor Jira sprints, analyze health, predict completion, and deliver reports to Slack.

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                    Scheduler & Triggers                          │
│              (Periodic tasks & Event-driven)                     │
└─────────────────────────────────────────────────────────────────┘
         ↓                    ↓                    ↓
┌──────────────────┐  ┌──────────────────┐  ┌──────────────────┐
│ Data Collection  │  │ Analysis Engine  │  │  Alert Engine    │
│   (Jira API)     │  │  (Health Calc)   │  │  (Conditions)    │
└──────────────────┘  └──────────────────┘  └──────────────────┘
         ↓                    ↓                    ↓
┌──────────────────┐  ┌──────────────────┐  ┌──────────────────┐
│ State Manager    │  │ Report Generator │  │ Slack Integration│
│  (Persistence)   │  │  (Formatting)    │  │  (Messaging)     │
└──────────────────┘  └──────────────────┘  └──────────────────┘
         ↓                    ↓                    ↓
┌──────────────────────────────────────────────────────────────────┐
│              Error Handling & Resilience                          │
│         (Error tracking, Graceful degradation)                   │
└──────────────────────────────────────────────────────────────────┘
```

---

## 1. Data Collection Layer

**Location**: `src/data_collection/`

### Purpose
Fetches sprint and issue data from Jira API with error handling and retry logic.

### Key Classes
- `JiraClient` - Jira API client with authentication and retry logic

### Key Methods
- `fetch_active_sprints(board_id)` - Get active sprints for a board
- `fetch_sprint_issues(sprint_id)` - Get all issues in a sprint
- `fetch_issue_details(issue_key)` - Get detailed issue information

### Configuration
```python
JIRA_API_BASE = "https://your-domain.atlassian.net/rest/api/3"
JIRA_TOKEN = "your-jira-token"  # From environment variable
MAX_RETRIES = 3
INITIAL_DELAY = 1  # seconds
```

### Error Handling
- Exponential backoff retry (1s, 2s, 4s)
- Handles 401 Unauthorized (authentication errors)
- Handles 429 Rate Limit (rate limiting)
- Handles connection timeouts
- Logs all errors with context

### Integration Points
- **Input**: Board IDs from configuration
- **Output**: Sprint and Issue data models
- **Dependencies**: requests, logger, retry decorator

### Example Usage
```python
from src.data_collection import JiraClient

client = JiraClient(token="xoxb-...")
sprints = client.fetch_active_sprints(board_id="PROJ")
issues = client.fetch_sprint_issues(sprint_id=123)
```

---

## 2. Sprint State Manager

**Location**: `src/state_manager/`

### Purpose
Maintains persistent sprint state across operations and restarts.

### Key Classes
- `SprintStateManager` - Manages sprint state persistence

### Key Methods
- `load_state()` - Load state from storage
- `save_state(sprint_data)` - Save state to storage
- `get_sprint_state(sprint_id)` - Get state for specific sprint
- `update_sprint_state(sprint_id, updates)` - Update sprint state

### Configuration
```python
STATE_DIR = "data/state"  # Directory for state files
STATE_FORMAT = "json"  # JSON format for state files
ATOMIC_WRITES = True  # Use atomic writes to prevent corruption
```

### Features
- Atomic writes to prevent corruption
- State validation on load
- Automatic recovery from corrupted state
- Multi-sprint state management
- State change tracking with timestamps

### Integration Points
- **Input**: Sprint data from Analysis Engine
- **Output**: Persisted state for recovery
- **Dependencies**: logger, file system

### Example Usage
```python
from src.state_manager import SprintStateManager

manager = SprintStateManager()
state = manager.load_state()
manager.save_state(sprint_data)
```

---

## 3. Analysis Engine

**Location**: `src/analysis/`

### Purpose
Calculates sprint health, predicts completion, and identifies risks.

### Key Classes
- `HealthCalculator` - Calculates sprint health metrics
- `Forecaster` - Predicts completion probability
- `BlockerDetector` - Identifies blockers
- `RetrospectiveAnalyzer` - Analyzes completed sprints

### Key Methods
- `calculate_health(sprint_data)` - Calculate health classification
- `predict_completion(sprint_data)` - Predict completion probability
- `detect_blockers(sprint_data)` - Identify blocking issues
- `analyze_retrospective(sprint_data)` - Analyze sprint results

### Metrics Calculated
- **Completion %**: Completed points / Total points
- **Velocity Trend**: Current velocity vs. last 3 sprints
- **Health Classification**: Healthy (>80%), At Risk (50-80%), Critical (<50%)
- **Completion Probability**: 0-100% based on velocity and time remaining
- **Spillover Risk**: Probability of issues not completing

### Configuration
```python
HEALTH_THRESHOLDS = {
    "healthy": 0.80,
    "at_risk": 0.50,
    "critical": 0.00
}
BLOCKER_CRITERIA = ["blocked", "zero_progress_2days", "unresolved_dependencies"]
```

### Integration Points
- **Input**: Sprint and Issue data from Data Collection
- **Output**: Health metrics and predictions
- **Dependencies**: logger, state manager

### Example Usage
```python
from src.analysis import HealthCalculator, Forecaster

health_calc = HealthCalculator()
health = health_calc.calculate_health(sprint_data)

forecaster = Forecaster()
completion_prob = forecaster.predict_completion(sprint_data)
```

---

## 4. Alert Engine

**Location**: `src/alerts/`

### Purpose
Generates alerts based on sprint conditions and deduplicates them.

### Key Classes
- `AlertEngine` - Generates and manages alerts

### Key Methods
- `generate_alerts(sprint_data)` - Generate alerts for current conditions
- `deduplicate_alerts(alerts)` - Remove duplicate alerts
- `get_alert_history()` - Get historical alerts

### Alert Types
- **Blocker Alert** (High): When blockers are detected
- **Completion Alert** (Medium/High): When completion probability drops
- **Health Alert** (Medium/High): When health classification changes

### Configuration
```python
ALERT_DEDUP_WINDOW = 4  # hours
COMPLETION_THRESHOLD_MEDIUM = 0.60
COMPLETION_THRESHOLD_HIGH = 0.40
```

### Integration Points
- **Input**: Health metrics from Analysis Engine
- **Output**: Alerts for reporting and Slack
- **Dependencies**: logger, state manager

### Example Usage
```python
from src.alerts import AlertEngine

engine = AlertEngine()
alerts = engine.generate_alerts(sprint_data)
```

---

## 5. Report Generator

**Location**: `src/reporting/`

### Purpose
Formats sprint data into human-readable reports for Slack.

### Key Classes
- `ReportGenerator` - Generates sprint reports
- `SlackFormatter` - Formats reports for Slack

### Key Methods
- `generate_daily_report(sprint_data)` - Generate daily standup report
- `generate_retrospective_report(sprint_data)` - Generate sprint retrospective
- `format_for_slack(report)` - Format report as Slack message

### Report Contents
- Sprint name and status
- Completion percentage
- Health classification
- Blocker summary
- At-risk issues
- Completion probability
- Key metrics

### Configuration
```python
REPORT_TIME = "09:00"  # Daily report time
REPORT_TIMEZONE = "UTC"
INCLUDE_METRICS = ["completion", "velocity", "blockers", "at_risk"]
```

### Integration Points
- **Input**: Sprint data and alerts from Analysis Engine
- **Output**: Formatted reports for Slack
- **Dependencies**: logger, slack formatter

### Example Usage
```python
from src.reporting import ReportGenerator

generator = ReportGenerator()
report = generator.generate_daily_report(sprint_data)
```

---

## 6. Slack Integration

**Location**: `src/slack_integration/`

### Purpose
Posts messages and alerts to Slack with rate limiting and queuing.

### Key Classes
- `SlackClient` - Slack API client

### Key Methods
- `post_message(channel, text, blocks)` - Post message to Slack
- `post_alert(channel, title, severity, description)` - Post alert
- `queue_message(channel, text, priority)` - Queue message for delivery
- `process_message_queue()` - Process queued messages

### Features
- Message queuing with priority ordering
- Rate limiting with exponential backoff
- On-call member mentions for critical alerts
- Message sanitization to prevent token exposure
- Retry logic with exponential backoff

### Configuration
```python
SLACK_TOKEN = "xoxb-..."  # From environment variable
SLACK_ALERT_CHANNEL = "#sprint-alerts"
SLACK_REPORT_CHANNEL = "#sprint-reports"
RATE_LIMIT_BACKOFF = 60  # seconds
MESSAGE_QUEUE_MAX_SIZE = 1000
```

### Integration Points
- **Input**: Reports and alerts from Report Generator and Alert Engine
- **Output**: Messages posted to Slack
- **Dependencies**: requests, logger, retry decorator

### Example Usage
```python
from src.slack_integration import SlackClient

client = SlackClient(token="xoxb-...")
client.post_message(channel="#reports", text="Sprint update")
client.post_alert(channel="#alerts", title="Blocker", severity="High", description="...")
```

---

## 7. Scheduler

**Location**: `src/scheduler/`

### Purpose
Schedules periodic tasks and manages event-driven triggers.

### Key Classes
- `Scheduler` - Background scheduler for tasks and events

### Key Methods
- `schedule_periodic_task(task_id, func, interval_minutes)` - Schedule periodic task
- `schedule_daily_task(task_id, func, hour, minute)` - Schedule daily task
- `register_event_handler(event_type, handler)` - Register event handler
- `trigger_event(event_type, **kwargs)` - Trigger event

### Scheduled Tasks
- Hourly sprint data fetching
- Daily report generation (configurable time)
- Periodic health analysis

### Event Types
- `blocker_detected` - When blockers are found
- `health_changed` - When health classification changes
- `completion_probability_changed` - When completion probability drops
- `sprint_ended` - When sprint ends

### Integration Points
- **Input**: Configuration for task schedules
- **Output**: Triggers for data collection, analysis, and reporting
- **Dependencies**: apscheduler, logger

### Example Usage
```python
from src.scheduler import Scheduler

scheduler = Scheduler()
scheduler.start()
scheduler.schedule_periodic_task("fetch_sprints", fetch_data, interval_minutes=60)
scheduler.schedule_daily_task("daily_report", generate_report, hour=9, minute=0)
```

---

## 8. Error Handling & Resilience

**Location**: `src/error_handling/`

### Purpose
Tracks errors and provides graceful degradation for component failures.

### Key Classes
- `ErrorTracker` - Tracks operations and error rates
- `ResilienceHandler` - Manages component failures and fallbacks

### Key Methods
- `record_operation(operation_name, success, error)` - Record operation result
- `get_error_rate()` - Get current error rate
- `execute_with_fallback(component, func)` - Execute with fallback

### Features
- Error rate monitoring with configurable threshold
- Per-operation error tracking
- Component health monitoring
- Fallback handler support
- Error isolation between components

### Configuration
```python
ERROR_WINDOW_MINUTES = 60
ERROR_THRESHOLD = 0.10  # 10%
```

### Integration Points
- **Input**: Operation results from all components
- **Output**: Error alerts and component status
- **Dependencies**: logger

### Example Usage
```python
from src.error_handling import ErrorTracker, ResilienceHandler

tracker = ErrorTracker()
tracker.record_operation("fetch_data", success=True, duration_ms=100)

handler = ResilienceHandler()
handler.register_component("data_collection")
result = handler.execute_with_fallback("data_collection", fetch_data)
```

---

## Component Interactions

### Data Flow

1. **Scheduler** triggers periodic data fetching
2. **Data Collection** fetches sprint and issue data from Jira
3. **State Manager** persists the data
4. **Analysis Engine** calculates health and predictions
5. **Alert Engine** generates alerts based on conditions
6. **Report Generator** formats data into reports
7. **Slack Integration** posts reports and alerts to Slack
8. **Error Handling** tracks errors and manages failures

### Event Flow

1. **Scheduler** triggers event (e.g., `blocker_detected`)
2. **Alert Engine** registers handler for event
3. **Analysis Engine** detects condition and triggers event
4. **Alert Engine** generates alert
5. **Slack Integration** posts alert to Slack

---

## Configuration

All components are configured via environment variables:

```bash
# Jira Configuration
JIRA_API_BASE=https://your-domain.atlassian.net/rest/api/3
JIRA_TOKEN=your-jira-token
JIRA_BOARD_IDS=PROJ1,PROJ2

# Slack Configuration
SLACK_TOKEN=xoxb-your-slack-token
SLACK_ALERT_CHANNEL=#sprint-alerts
SLACK_REPORT_CHANNEL=#sprint-reports

# Scheduler Configuration
REPORT_TIME=09:00
REPORT_TIMEZONE=UTC

# Error Handling Configuration
ERROR_THRESHOLD=0.10
ERROR_WINDOW_MINUTES=60
```

---

## Error Handling

All components implement comprehensive error handling:

1. **Try-Catch Blocks**: All API calls wrapped in try-catch
2. **Logging**: Errors logged with full context and stack trace
3. **Retry Logic**: Transient failures retried with exponential backoff
4. **Fallback Handlers**: Critical operations have fallback handlers
5. **Error Tracking**: All errors tracked for monitoring
6. **Graceful Degradation**: One component failure doesn't affect others

---

## Testing

Each component has comprehensive unit tests:

- **Data Collection**: 30+ tests for API calls and error handling
- **State Manager**: 20+ tests for persistence and validation
- **Analysis Engine**: 40+ tests for calculations and predictions
- **Alert Engine**: 25+ tests for alert generation and deduplication
- **Report Generator**: 20+ tests for formatting and content
- **Slack Integration**: 67 tests for messaging and rate limiting
- **Scheduler**: 39 tests for task scheduling and events
- **Error Handling**: 38 tests for tracking and resilience

**Total**: 280+ unit tests with >90% code coverage

---

## Performance Targets

- Sprint analysis: <30 seconds for 50 issues
- Multi-board fetching: <60 seconds
- Report generation: <5 seconds
- Slack posting: <10 seconds
- Memory usage: <512 MB for single sprint

---

## Security

- Tokens loaded from environment variables only
- Tokens never logged or displayed
- Data sanitization before logging
- Secure state storage (no tokens in state)
- Token rotation support

---

## Extension Points

The system is designed for easy extension:

1. **New Alert Conditions**: Add to Alert Engine
2. **New Report Formats**: Add to Report Generator
3. **New Integrations**: Create new integration module
4. **Custom Metrics**: Add to Analysis Engine
5. **Custom Schedulers**: Add to Scheduler

---

## Troubleshooting

See TROUBLESHOOTING_GUIDE.md for common issues and solutions.

---

## API Reference

See API_DOCUMENTATION.md for detailed API documentation.
