# Sprint Tracking Agent

An autonomous Python-based agent that monitors Jira sprints in real-time, analyzes sprint health, predicts completion outcomes, and delivers daily standup summaries to Slack.

## Features

- **Real-time Sprint Monitoring**: Continuously fetch and track sprint progress from Jira
- **Sprint Health Analysis**: Calculate comprehensive health metrics and classify sprint status
- **Blocker Detection**: Automatically identify and escalate blocked issues
- **Completion Prediction**: Predict sprint completion probability and spillover risk
- **Daily Standup Reports**: Generate concise, actionable daily summaries for Slack
- **Alert Generation**: Real-time alerts for sprint risks with deduplication
- **Retrospective Analysis**: Analyze sprint outcomes and identify improvement areas
- **Multi-Board Support**: Monitor multiple Jira boards simultaneously
- **Modular Architecture**: Six independent components for easy testing and maintenance

## Quick Start

### Prerequisites

- Python 3.9+
- Jira Cloud account with API token
- Slack workspace with bot token
- Git

### Installation

1. Clone the repository:
```bash
git clone https://github.com/your-org/sprint-tracking-agent.git
cd sprint-tracking-agent
```

2. Create a virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Create `.env` file from template:
```bash
cp config/.env.example .env
```

5. Configure your Jira and Slack tokens in `.env`:
```bash
JIRA_URL=https://your-jira.atlassian.net
JIRA_TOKEN=your-jira-api-token
JIRA_BOARD_IDS=PROJ,TEAM
SLACK_TOKEN=xoxb-your-slack-token
SLACK_CHANNEL_STANDUP=#engineering
SLACK_CHANNEL_ALERTS=#alerts
```

6. Run the agent:
```bash
python -m src.main
```

## Configuration

See `config/.env.example` for all available configuration options.

### Key Configuration Variables

- `JIRA_URL`: Your Jira Cloud instance URL
- `JIRA_TOKEN`: Jira API token (create at https://id.atlassian.com/manage-profile/security/api-tokens)
- `JIRA_BOARD_IDS`: Comma-separated list of Jira board IDs to monitor
- `SLACK_TOKEN`: Slack bot token (create at https://api.slack.com/apps)
- `SLACK_CHANNEL_STANDUP`: Slack channel for daily standup reports
- `SLACK_CHANNEL_ALERTS`: Slack channel for alerts
- `STANDUP_TIME`: Time to generate daily standup (default: 09:00)
- `LOG_LEVEL`: Logging level (DEBUG, INFO, WARNING, ERROR)

## Project Structure

```
sprint-tracking-agent/
├── src/
│   ├── models/              # Data models (Sprint, Issue, Alert, etc.)
│   ├── data_collection/     # Jira API client
│   ├── state_manager/       # State persistence
│   ├── analysis/            # Health calculation, forecasting
│   ├── alerts/              # Alert generation
│   ├── reporting/           # Report generation
│   ├── slack_integration/   # Slack API client
│   ├── scheduler/           # Task scheduling
│   ├── utils/               # Utilities (retry, sanitization, validation)
│   ├── config.py            # Configuration management
│   ├── logger.py            # Logging infrastructure
│   └── main.py              # Entry point
├── tests/
│   ├── unit/                # Unit tests
│   ├── integration/         # Integration tests
│   ├── property_based/      # Property-based tests
│   └── performance/         # Performance tests
├── docs/                    # Documentation
├── config/                  # Configuration templates
├── data/                    # Runtime data (state, history, audit)
├── pyproject.toml           # Project configuration
├── requirements.txt         # Python dependencies
└── README.md                # This file
```

## Development

### Running Tests

```bash
# Run all tests
pytest tests/ -v

# Run with coverage
pytest tests/ -v --cov=src --cov-report=html

# Run specific test category
pytest tests/unit/ -v
pytest tests/integration/ -v
pytest tests/property_based/ -v
pytest tests/performance/ -v
```

### Code Quality

```bash
# Format code
black src/ tests/

# Sort imports
isort src/ tests/

# Lint code
flake8 src/ tests/

# Type checking
mypy src/
```

### Architecture

The system is organized into 6 modular components:

1. **Data Collection Layer** - Fetches sprint data from Jira API
2. **Sprint State Manager** - Persists and tracks sprint state
3. **Analysis Engine** - Calculates health metrics and predictions
4. **Alert Engine** - Generates and deduplicates alerts
5. **Report Generator** - Creates daily summaries and retrospectives
6. **Slack Integration** - Posts messages to Slack

See `docs/ARCHITECTURE.md` for detailed architecture documentation.

## Documentation

- [Architecture](docs/ARCHITECTURE.md) - System design and component interactions
- [Components](docs/COMPONENTS.md) - Detailed component documentation
- [API Reference](docs/API.md) - Public API documentation
- [Deployment Guide](docs/DEPLOYMENT.md) - Production deployment instructions
- [Troubleshooting](docs/TROUBLESHOOTING.md) - Common issues and solutions

## Contributing

1. Create a feature branch: `git checkout -b feature/your-feature`
2. Make your changes and add tests
3. Run tests and linting: `pytest tests/ && black src/ && flake8 src/`
4. Commit your changes: `git commit -am 'Add your feature'`
5. Push to the branch: `git push origin feature/your-feature`
6. Create a Pull Request

## Security

- Never commit `.env` files or API tokens
- Always use environment variables for sensitive data
- Review `docs/SECURITY.md` for security best practices
- Report security issues to security@example.com

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Support

For issues, questions, or suggestions:
- Open an issue on GitHub
- Check the [Troubleshooting Guide](docs/TROUBLESHOOTING.md)
- Review the [FAQ](docs/FAQ.md)

## Roadmap

- [ ] GitHub integration for PR status
- [ ] Confluence integration for retrospectives
- [ ] Web dashboard for sprint visualization
- [ ] Custom alert conditions
- [ ] Advanced analytics and trend analysis
- [ ] Team velocity analysis
- [ ] Predictive sprint planning

## Acknowledgments

Built with Python, Jira API, and Slack API.
