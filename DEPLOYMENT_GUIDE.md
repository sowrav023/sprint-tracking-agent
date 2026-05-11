# Sprint Tracking Agent - Deployment Guide

## Table of Contents

1. [Prerequisites](#prerequisites)
2. [Installation](#installation)
3. [Configuration](#configuration)
4. [Running the Agent](#running-the-agent)
5. [Monitoring](#monitoring)
6. [Troubleshooting](#troubleshooting)
7. [Production Deployment](#production-deployment)

---

## Prerequisites

### System Requirements
- Python 3.9 or higher
- 512 MB RAM minimum
- 100 MB disk space
- Network access to Jira and Slack APIs

### Required Accounts
- Jira account with API token
- Slack workspace with bot token
- Configured Jira board(s)
- Slack channels for reports and alerts

---

## Installation

### 1. Clone the Repository

```bash
git clone https://github.com/your-org/sprint-tracking-agent.git
cd sprint-tracking-agent
```

### 2. Create Virtual Environment

```bash
# Using venv
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Or using conda
conda create -n sprint-agent python=3.9
conda activate sprint-agent
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Verify Installation

```bash
python -m pytest tests/unit/ -v
# Should see all tests passing
```

---

## Configuration

### 1. Create Environment File

Create `.env` file in project root:

```bash
# Jira Configuration
JIRA_API_BASE=https://your-domain.atlassian.net/rest/api/3
JIRA_TOKEN=your-jira-api-token
JIRA_BOARD_IDS=PROJ1,PROJ2,PROJ3

# Slack Configuration
SLACK_TOKEN=xoxb-your-slack-bot-token
SLACK_ALERT_CHANNEL=#sprint-alerts
SLACK_REPORT_CHANNEL=#sprint-reports

# Scheduler Configuration
REPORT_TIME=09:00
REPORT_TIMEZONE=UTC

# Error Handling Configuration
ERROR_THRESHOLD=0.10
ERROR_WINDOW_MINUTES=60

# Logging Configuration
LOG_LEVEL=INFO
LOG_FILE=logs/sprint-agent.log
```

### 2. Get Jira API Token

1. Go to https://id.atlassian.com/manage-profile/security/api-tokens
2. Click "Create API token"
3. Copy the token and add to `.env`

### 3. Get Slack Bot Token

1. Go to https://api.slack.com/apps
2. Create new app or select existing
3. Go to "OAuth & Permissions"
4. Add scopes: `chat:write`, `chat:write.public`
5. Install app to workspace
6. Copy "Bot User OAuth Token" and add to `.env`

### 4. Configure Slack Channels

1. Create channels for alerts and reports (or use existing)
2. Invite bot to channels
3. Add channel names to `.env`

### 5. Verify Configuration

```bash
python -c "from src.config import Config; c = Config(); print('Configuration loaded successfully')"
```

---

## Running the Agent

### Development Mode

```bash
# Run with logging to console
python -m sprint_tracking_agent.main

# Or with debug logging
LOG_LEVEL=DEBUG python -m sprint_tracking_agent.main
```

### Background Mode (Linux/Mac)

```bash
# Using nohup
nohup python -m sprint_tracking_agent.main > logs/agent.log 2>&1 &

# Or using screen
screen -S sprint-agent
python -m sprint_tracking_agent.main
# Press Ctrl+A then D to detach
```

### Background Mode (Windows)

```bash
# Using Task Scheduler
# Create a batch file: run_agent.bat
@echo off
cd C:\path\to\sprint-tracking-agent
python -m sprint_tracking_agent.main

# Then schedule with Task Scheduler
```

### Docker Deployment

```dockerfile
FROM python:3.9-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

CMD ["python", "-m", "sprint_tracking_agent.main"]
```

```bash
# Build image
docker build -t sprint-tracking-agent .

# Run container
docker run -d \
  --name sprint-agent \
  -e JIRA_TOKEN=your-token \
  -e SLACK_TOKEN=your-token \
  -v /path/to/data:/app/data \
  sprint-tracking-agent
```

---

## Monitoring

### Check Agent Status

```bash
# Check if process is running
ps aux | grep sprint_tracking_agent

# Check logs
tail -f logs/sprint-agent.log

# Check error rate
python -c "from src.error_handling import ErrorTracker; t = ErrorTracker(); print(f'Error rate: {t.get_error_rate()}')"
```

### Monitor Slack Messages

1. Check #sprint-alerts for alerts
2. Check #sprint-reports for daily reports
3. Look for error messages in logs

### Performance Monitoring

```bash
# Check memory usage
ps aux | grep sprint_tracking_agent | grep -v grep

# Check disk usage
du -sh data/

# Check log file size
ls -lh logs/
```

---

## Troubleshooting

### Agent Not Starting

**Problem**: Process exits immediately

**Solution**:
1. Check `.env` file exists and is readable
2. Verify all required environment variables are set
3. Check Python version: `python --version`
4. Check logs: `tail -f logs/sprint-agent.log`

### Jira Connection Error

**Problem**: "Failed to connect to Jira"

**Solution**:
1. Verify JIRA_API_BASE is correct
2. Verify JIRA_TOKEN is valid
3. Check network connectivity: `curl https://your-domain.atlassian.net`
4. Verify token has API access permissions

### Slack Connection Error

**Problem**: "Failed to post to Slack"

**Solution**:
1. Verify SLACK_TOKEN is valid
2. Verify bot is invited to channels
3. Check channel names in `.env`
4. Verify token has `chat:write` scope

### No Reports Being Generated

**Problem**: Daily reports not appearing in Slack

**Solution**:
1. Check REPORT_TIME in `.env`
2. Verify scheduler is running: check logs for "Scheduler started"
3. Check error rate: `tail -f logs/sprint-agent.log | grep ERROR`
4. Verify Slack channel is correct

### High Error Rate

**Problem**: Error rate exceeds threshold

**Solution**:
1. Check logs for error messages
2. Verify API tokens are still valid
3. Check network connectivity
4. Verify rate limits not exceeded
5. Check component status: `python -c "from src.error_handling import ResilienceHandler; h = ResilienceHandler(); print(h.get_all_component_status())"`

### Memory Usage Too High

**Problem**: Process using >512 MB RAM

**Solution**:
1. Check for memory leaks in logs
2. Reduce number of boards being monitored
3. Reduce state retention window
4. Restart agent to clear memory

---

## Production Deployment

### 1. Use Process Manager

**Using systemd (Linux)**:

Create `/etc/systemd/system/sprint-agent.service`:

```ini
[Unit]
Description=Sprint Tracking Agent
After=network.target

[Service]
Type=simple
User=sprint-agent
WorkingDirectory=/opt/sprint-tracking-agent
Environment="PATH=/opt/sprint-tracking-agent/venv/bin"
EnvironmentFile=/opt/sprint-tracking-agent/.env
ExecStart=/opt/sprint-tracking-agent/venv/bin/python -m sprint_tracking_agent.main
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

```bash
# Enable and start service
sudo systemctl enable sprint-agent
sudo systemctl start sprint-agent

# Check status
sudo systemctl status sprint-agent

# View logs
sudo journalctl -u sprint-agent -f
```

**Using supervisor**:

Create `/etc/supervisor/conf.d/sprint-agent.conf`:

```ini
[program:sprint-agent]
command=/opt/sprint-tracking-agent/venv/bin/python -m sprint_tracking_agent.main
directory=/opt/sprint-tracking-agent
user=sprint-agent
autostart=true
autorestart=true
redirect_stderr=true
stdout_logfile=/var/log/sprint-agent.log
```

```bash
# Update supervisor
sudo supervisorctl reread
sudo supervisorctl update

# Check status
sudo supervisorctl status sprint-agent
```

### 2. Set Up Logging

Create `logging.conf`:

```ini
[loggers]
keys=root

[handlers]
keys=console,file

[formatters]
keys=standard

[logger_root]
level=INFO
handlers=console,file

[handler_console]
class=StreamHandler
level=INFO
formatter=standard
args=(sys.stdout,)

[handler_file]
class=handlers.RotatingFileHandler
level=INFO
formatter=standard
args=('logs/sprint-agent.log', 'a', 10485760, 5)

[formatter_standard]
format=%(asctime)s - %(name)s - %(levelname)s - %(message)s
```

### 3. Set Up Monitoring

**Using Prometheus**:

```python
# Add to main.py
from prometheus_client import start_http_server, Counter, Gauge

# Start metrics server
start_http_server(8000)

# Create metrics
operations_total = Counter('operations_total', 'Total operations')
errors_total = Counter('errors_total', 'Total errors')
error_rate = Gauge('error_rate', 'Current error rate')
```

**Using Datadog**:

```bash
pip install datadog
```

```python
# Add to main.py
from datadog import initialize, api

options = {
    'api_key': 'your-api-key',
    'app_key': 'your-app-key'
}
initialize(**options)
```

### 4. Set Up Backups

```bash
# Backup state directory daily
0 2 * * * tar -czf /backups/sprint-agent-state-$(date +\%Y\%m\%d).tar.gz /opt/sprint-tracking-agent/data/state/

# Backup logs weekly
0 3 * * 0 tar -czf /backups/sprint-agent-logs-$(date +\%Y\%m\%d).tar.gz /var/log/sprint-agent.log
```

### 5. Set Up Alerts

**Email alerts on errors**:

```python
# Add to error_handling.py
import smtplib
from email.mime.text import MIMEText

def send_error_alert(error_message):
    msg = MIMEText(error_message)
    msg['Subject'] = 'Sprint Agent Error'
    msg['From'] = 'sprint-agent@example.com'
    msg['To'] = 'ops@example.com'
    
    with smtplib.SMTP('localhost') as server:
        server.send_message(msg)
```

---

## Scaling

### Multiple Boards

The agent supports monitoring multiple boards:

```bash
JIRA_BOARD_IDS=PROJ1,PROJ2,PROJ3,PROJ4
```

Each board is processed independently without blocking others.

### Multiple Instances

For high availability, run multiple instances:

1. Use load balancer for Slack webhook
2. Use shared state storage (e.g., S3, NFS)
3. Use distributed scheduler (e.g., Celery)

---

## Maintenance

### Regular Tasks

- **Daily**: Check logs for errors
- **Weekly**: Review error rate and performance metrics
- **Monthly**: Update dependencies: `pip install -r requirements.txt --upgrade`
- **Quarterly**: Review and update configuration

### Updating

```bash
# Pull latest changes
git pull origin main

# Update dependencies
pip install -r requirements.txt --upgrade

# Run tests
python -m pytest tests/ -v

# Restart agent
sudo systemctl restart sprint-agent
```

---

## Support

For issues or questions:

1. Check TROUBLESHOOTING_GUIDE.md
2. Review logs: `tail -f logs/sprint-agent.log`
3. Check component status
4. Contact ops team

---

## Appendix: Environment Variables Reference

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| JIRA_API_BASE | Yes | - | Jira API base URL |
| JIRA_TOKEN | Yes | - | Jira API token |
| JIRA_BOARD_IDS | Yes | - | Comma-separated board IDs |
| SLACK_TOKEN | Yes | - | Slack bot token |
| SLACK_ALERT_CHANNEL | Yes | - | Slack alert channel |
| SLACK_REPORT_CHANNEL | Yes | - | Slack report channel |
| REPORT_TIME | No | 09:00 | Daily report time (HH:MM) |
| REPORT_TIMEZONE | No | UTC | Report timezone |
| ERROR_THRESHOLD | No | 0.10 | Error rate threshold |
| ERROR_WINDOW_MINUTES | No | 60 | Error tracking window |
| LOG_LEVEL | No | INFO | Logging level |
| LOG_FILE | No | logs/sprint-agent.log | Log file path |
