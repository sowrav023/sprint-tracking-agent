# 🚀 Sprint Tracking Agent - START HERE

Welcome! This document will get you up and running with the Sprint Tracking Agent in 5 minutes.

## What Is This?

An autonomous Python agent that:
- 📊 Monitors Jira sprints in real-time
- 🎯 Analyzes sprint health and predicts completion
- 🚨 Detects blockers and risks automatically
- 💬 Posts daily standup summaries to Slack
- 📈 Generates sprint retrospectives

## Quick Start (5 minutes)

### 1. Install Dependencies
```bash
cd sprint-tracking-agent
pip install -r requirements.txt
```

### 2. Set Up Configuration
```bash
cp config/.env.example .env
```

Edit `.env` with your credentials:
```bash
JIRA_URL=https://your-jira.atlassian.net
JIRA_TOKEN=your-jira-api-token
JIRA_BOARD_IDS=PROJ,TEAM
SLACK_TOKEN=xoxb-your-slack-token
SLACK_CHANNEL_STANDUP=#engineering
SLACK_CHANNEL_ALERTS=#alerts
```

### 3. Verify Installation
```bash
pytest tests/ -v
```

You should see 36+ tests passing ✅

## Project Structure

```
sprint-tracking-agent/
├── src/                    # Source code
│   ├── config.py          # Configuration management
│   ├── logger.py          # Logging with sanitization
│   ├── models/            # Data models (Sprint, Issue, Alert, etc.)
│   └── utils/             # Utilities (retry, sanitization, validation)
├── tests/                 # Test suite (36+ tests)
├── config/                # Configuration templates
├── docs/                  # Documentation (coming in Phase 2)
└── README.md              # Full documentation
```

## What's Implemented (Phase 1)

✅ **Foundation Layer**
- Configuration management with validation
- Logging with automatic token sanitization
- Type-safe data models (Sprint, Issue, Alert, etc.)
- Comprehensive testing framework
- Utility functions (retry, sanitization, validation)

## What's Next (Phase 2)

🔄 **Data Collection Layer**
- Jira API client
- Sprint and issue fetching
- Multi-board support
- Error handling and retries

## Key Features

### 1. Secure Configuration
```python
from src.config import get_config

config = get_config()
board_ids = config.get_board_ids()  # ["PROJ", "TEAM"]
```

### 2. Automatic Sanitization
Tokens and passwords are automatically removed from logs:
```python
logger.info("API call", token="secret123")
# Output: "API call | token=***"
```

### 3. Type-Safe Models
```python
from src.models import Sprint, Issue, SprintHealth

sprint = Sprint(
    id="1",
    name="Sprint 1",
    board_id="TEST",
    start_date=datetime.utcnow(),
    end_date=datetime.utcnow() + timedelta(days=14),
    state=SprintState.ACTIVE,
)

# Calculate metrics
completion = sprint.completion_percentage()
blocked = sprint.get_blocked_issues()
```

### 4. Comprehensive Testing
```bash
# Run all tests
pytest tests/ -v

# Run with coverage
pytest tests/ -v --cov=src

# Run specific test
pytest tests/unit/test_config.py -v
```

## Documentation

- **README.md** - Full project documentation
- **NEXT_STEPS.md** - Phase 2 implementation guide
- **PHASE_1_SUMMARY.md** - Phase 1 overview
- **COMPLETION_REPORT.md** - Detailed completion report
- **IMPLEMENTATION_STATUS.md** - Current status

## Common Tasks

### Run Tests
```bash
pytest tests/ -v
```

### Check Code Quality
```bash
black src/ tests/        # Format code
flake8 src/ tests/       # Lint code
mypy src/                # Type checking
```

### View Configuration
```bash
cat config/.env.example
```

### Check Logs
```bash
tail -f logs/sprint_tracking_agent.log
```

## Troubleshooting

### Import Error: "No module named 'src'"
Make sure you're in the `sprint-tracking-agent` directory:
```bash
cd sprint-tracking-agent
python -c "from src.config import get_config; print('✅ OK')"
```

### Configuration Error
Check that `.env` file exists and has required variables:
```bash
ls -la .env
cat .env | grep JIRA_URL
```

### Test Failures
Make sure all dependencies are installed:
```bash
pip install -r requirements.txt
pytest tests/ -v
```

## Next Steps

1. **Read the documentation**
   - Start with `README.md`
   - Review `NEXT_STEPS.md` for Phase 2

2. **Understand the architecture**
   - Review `src/models/` for data structures
   - Check `src/config.py` for configuration
   - Look at `src/logger.py` for logging

3. **Run the tests**
   - Execute `pytest tests/ -v`
   - Review test files to understand patterns

4. **Prepare for Phase 2**
   - Get your Jira API token ready
   - Identify custom fields in your Jira instance
   - Plan your Slack channels

## Getting Help

### Documentation
- Full README: `README.md`
- Phase 2 Guide: `NEXT_STEPS.md`
- Implementation Status: `IMPLEMENTATION_STATUS.md`

### Code Examples
- Configuration: `tests/unit/test_config.py`
- Models: `tests/unit/test_models.py`
- Logging: `tests/unit/test_logger.py`

### Common Issues
See `TROUBLESHOOTING.md` (coming in Phase 2)

## Project Status

| Phase | Status | Duration | Files |
|-------|--------|----------|-------|
| 1: Foundation | ✅ Complete | 4.5 days | 23 |
| 2: Data Collection | 🔄 Next | 3-4 days | TBD |
| 3: State Management | ⏳ Planned | 1-2 days | TBD |
| 4: Analysis Engine | ⏳ Planned | 3-4 days | TBD |
| 5: Alert Engine | ⏳ Planned | 1-2 days | TBD |
| 6: Report Generator | ⏳ Planned | 2-3 days | TBD |
| 7: Slack Integration | ⏳ Planned | 1-2 days | TBD |
| 8: Scheduler | ⏳ Planned | 2-3 days | TBD |
| 9: Testing & Optimization | ⏳ Planned | 3-4 days | TBD |
| 10: Documentation & Deployment | ⏳ Planned | 1-2 days | TBD |

**Total Estimated Time**: 18-25 days for complete implementation

## Key Metrics

- **Tests**: 36+ unit tests
- **Coverage**: >90% for foundation layer
- **Code Quality**: PEP 8 compliant, type hints on all functions
- **Security**: No tokens in logs, automatic sanitization
- **Performance**: Configuration load <100ms, tests run in <5 seconds

## Quick Reference

### Configuration
```python
from src.config import get_config
config = get_config()
```

### Logging
```python
from src.logger import get_logger
logger = get_logger("my_component")
logger.info("Message", context="data")  # Tokens auto-sanitized
```

### Data Models
```python
from src.models import Sprint, Issue, Alert, SprintHealth
```

### Utilities
```python
from src.utils import retry_with_backoff, sanitize_data, validate_board_id
```

## Support

For questions or issues:
1. Check the documentation files
2. Review the test files for examples
3. Check the code comments
4. See `NEXT_STEPS.md` for Phase 2 details

---

**Ready to get started?**

1. ✅ Install dependencies: `pip install -r requirements.txt`
2. ✅ Set up configuration: `cp config/.env.example .env`
3. ✅ Run tests: `pytest tests/ -v`
4. ✅ Read documentation: `README.md`
5. ✅ Start Phase 2: See `NEXT_STEPS.md`

**Happy coding! 🚀**
