# Sprint Tracking Agent - Troubleshooting Guide

## Common Issues and Solutions

### 1. Agent Won't Start

#### Symptom
Process exits immediately or won't start

#### Diagnosis
```bash
# Check Python version
python --version  # Should be 3.9+

# Try running directly
python -m sprint_tracking_agent.main

# Check for errors
echo $?  # Non-zero means error
```

#### Solutions

**Missing dependencies**:
```bash
pip install -r requirements.txt
```

**Missing .env file**:
```bash
cp .env.example .env
# Edit .env with your configuration
```

**Invalid Python version**:
```bash
python3.9 -m sprint_tracking_agent.main
# Or upgrade Python
```

**Permission denied**:
```bash
chmod +x sprint_tracking_agent/main.py
```

---

### 2. Jira Connection Errors

#### Symptom
"Failed to connect to Jira" or "401 Unauthorized"

#### Diagnosis
```bash
# Test Jira connection
curl -H "Authorization: Bearer YOUR_TOKEN" \
  https://your-domain.atlassian.net/rest/api/3/myself

# Check token validity
python -c "from src.data_collection import JiraClient; c = JiraClient('YOUR_TOKEN'); print(c.validate_token())"
```

#### Solutions

**Invalid token**:
1. Go to https://id.atlassian.com/manage-profile/security/api-tokens
2. Create new token
3. Update JIRA_TOKEN in .env

**Wrong API base URL**:
```bash
# Should be:
JIRA_API_BASE=https://your-domain.atlassian.net/rest/api/3

# Not:
JIRA_API_BASE=https://your-domain.atlassian.net
```

**Network connectivity**:
```bash
# Test network
ping your-domain.atlassian.net
curl https://your-domain.atlassian.net

# Check firewall
sudo iptables -L | grep 443
```

**Rate limiting**:
```bash
# Check error logs
tail -f logs/sprint-agent.log | grep "429\|rate"

# Solution: Wait and retry, or increase retry delay
```

---

### 3. Slack Connection Errors

#### Symptom
"Failed to post to Slack" or "invalid_auth"

#### Diagnosis
```bash
# Test Slack connection
curl -X POST https://slack.com/api/auth.test \
  -H "Authorization: Bearer YOUR_TOKEN"

# Check token validity
python -c "from src.slack_integration import SlackClient; c = SlackClient('YOUR_TOKEN'); print(c.validate_token())"
```

#### Solutions

**Invalid token**:
1. Go to https://api.slack.com/apps
2. Select your app
3. Go to "OAuth & Permissions"
4. Copy "Bot User OAuth Token"
5. Update SLACK_TOKEN in .env

**Bot not in channel**:
```bash
# Invite bot to channel
# In Slack: /invite @sprint-agent

# Or check channel name
echo $SLACK_ALERT_CHANNEL  # Should be #channel-name
```

**Missing permissions**:
1. Go to https://api.slack.com/apps
2. Select your app
3. Go to "OAuth & Permissions"
4. Add scopes: `chat:write`, `chat:write.public`
5. Reinstall app to workspace

**Channel doesn't exist**:
```bash
# Create channel in Slack
# Or update .env with correct channel name
```

---

### 4. No Reports Being Generated

#### Symptom
Daily reports not appearing in Slack

#### Diagnosis
```bash
# Check if scheduler is running
tail -f logs/sprint-agent.log | grep "Scheduler"

# Check if tasks are scheduled
python -c "from src.scheduler import Scheduler; s = Scheduler(); print(s.get_all_jobs())"

# Check report time
echo $REPORT_TIME  # Should be HH:MM format
```

#### Solutions

**Wrong report time**:
```bash
# Check current time
date

# Update REPORT_TIME in .env
REPORT_TIME=09:00  # 24-hour format

# Restart agent
```

**Scheduler not running**:
```bash
# Check logs for scheduler errors
tail -f logs/sprint-agent.log | grep -i scheduler

# Restart agent
```

**No sprint data**:
```bash
# Check if sprints are being fetched
tail -f logs/sprint-agent.log | grep "sprint"

# Verify board IDs
echo $JIRA_BOARD_IDS

# Check Jira for active sprints
```

**Report generation error**:
```bash
# Check logs for report errors
tail -f logs/sprint-agent.log | grep -i report

# Check if analysis is working
python -c "from src.analysis import HealthCalculator; print('Analysis engine OK')"
```

---

### 5. High Error Rate

#### Symptom
Error rate exceeds threshold (>10%)

#### Diagnosis
```bash
# Check error rate
python -c "from src.error_handling import ErrorTracker; t = ErrorTracker(); print(f'Error rate: {t.get_error_rate()}')"

# Check recent errors
python -c "from src.error_handling import ErrorTracker; t = ErrorTracker(); print(t.get_recent_errors(5))"

# Check logs
tail -f logs/sprint-agent.log | grep ERROR
```

#### Solutions

**API rate limiting**:
```bash
# Check for 429 errors
tail -f logs/sprint-agent.log | grep 429

# Solution: Reduce fetch frequency or wait
```

**Network issues**:
```bash
# Check connectivity
ping your-domain.atlassian.net
ping slack.com

# Check DNS
nslookup your-domain.atlassian.net
```

**Invalid credentials**:
```bash
# Verify tokens
python -c "from src.data_collection import JiraClient; c = JiraClient('TOKEN'); print(c.validate_token())"
python -c "from src.slack_integration import SlackClient; c = SlackClient('TOKEN'); print(c.validate_token())"
```

**Component failure**:
```bash
# Check component status
python -c "from src.error_handling import ResilienceHandler; h = ResilienceHandler(); print(h.get_all_component_status())"

# Check specific component logs
tail -f logs/sprint-agent.log | grep "component_name"
```

---

### 6. Memory Usage Too High

#### Symptom
Process using >512 MB RAM

#### Diagnosis
```bash
# Check memory usage
ps aux | grep sprint_tracking_agent | grep -v grep

# Monitor memory over time
watch -n 1 'ps aux | grep sprint_tracking_agent | grep -v grep'

# Check for memory leaks
python -m memory_profiler sprint_tracking_agent/main.py
```

#### Solutions

**Too many boards**:
```bash
# Reduce number of boards
JIRA_BOARD_IDS=PROJ1,PROJ2  # Instead of many boards

# Or run separate instances for different boards
```

**State file too large**:
```bash
# Check state file size
du -sh data/state/

# Archive old state
tar -czf data/state-backup-$(date +%Y%m%d).tar.gz data/state/
rm -rf data/state/*
```

**Memory leak**:
```bash
# Restart agent
sudo systemctl restart sprint-agent

# Or run with memory limit
ulimit -v 524288  # 512 MB limit
```

---

### 7. Incorrect Sprint Data

#### Symptom
Sprint data is wrong or outdated

#### Diagnosis
```bash
# Check last fetch time
tail -f logs/sprint-agent.log | grep "fetch"

# Check state file
cat data/state/sprint_*.json | python -m json.tool

# Verify Jira data
curl -H "Authorization: Bearer TOKEN" \
  https://your-domain.atlassian.net/rest/api/3/board/BOARD_ID/sprint
```

#### Solutions

**Stale data**:
```bash
# Force refresh
python -c "from src.data_collection import JiraClient; c = JiraClient('TOKEN'); print(c.fetch_active_sprints('BOARD_ID'))"

# Or restart agent
```

**Wrong board ID**:
```bash
# List available boards
curl -H "Authorization: Bearer TOKEN" \
  https://your-domain.atlassian.net/rest/api/3/board

# Update JIRA_BOARD_IDS in .env
```

**Jira data changed**:
```bash
# Clear state and restart
rm -rf data/state/*
sudo systemctl restart sprint-agent
```

---

### 8. Alerts Not Being Generated

#### Symptom
No alerts appearing in Slack

#### Diagnosis
```bash
# Check if conditions are met
tail -f logs/sprint-agent.log | grep -i alert

# Check analysis results
python -c "from src.analysis import HealthCalculator; print('Analysis OK')"

# Check alert engine
python -c "from src.alerts import AlertEngine; print('Alert engine OK')"
```

#### Solutions

**No blockers detected**:
```bash
# Check blocker criteria
tail -f logs/sprint-agent.log | grep blocker

# Verify issues have "blocked" label or meet criteria
```

**Completion probability not low enough**:
```bash
# Check thresholds
# Medium alert: <60%
# High alert: <40%

# Check current probability
tail -f logs/sprint-agent.log | grep "completion"
```

**Alerts deduplicated**:
```bash
# Check deduplication window (4 hours)
# Same alert won't trigger twice in 4 hours

# Check alert history
python -c "from src.alerts import AlertEngine; e = AlertEngine(); print(e.get_alert_history())"
```

---

### 9. Performance Issues

#### Symptom
Agent running slowly or taking too long

#### Diagnosis
```bash
# Check operation duration
tail -f logs/sprint-agent.log | grep "duration"

# Profile code
python -m cProfile -s cumtime sprint_tracking_agent/main.py

# Check system resources
top
free -h
df -h
```

#### Solutions

**Slow Jira API**:
```bash
# Check Jira status
curl https://your-domain.atlassian.net/status

# Reduce fetch frequency
FETCH_INTERVAL=120  # Instead of 60 minutes

# Or optimize queries
```

**Slow analysis**:
```bash
# Check number of issues
tail -f logs/sprint-agent.log | grep "issues"

# Optimize analysis algorithms
# Or reduce number of boards
```

**Slow Slack posting**:
```bash
# Check rate limiting
tail -f logs/sprint-agent.log | grep "rate"

# Use message queue
# Already implemented in SlackClient
```

---

### 10. Logging Issues

#### Symptom
Logs not being written or too verbose

#### Diagnosis
```bash
# Check log file
ls -lh logs/

# Check log level
echo $LOG_LEVEL

# Check log file permissions
ls -l logs/sprint-agent.log
```

#### Solutions

**Log file not writable**:
```bash
# Fix permissions
chmod 666 logs/sprint-agent.log

# Or create logs directory
mkdir -p logs
chmod 755 logs
```

**Too verbose**:
```bash
# Change log level
LOG_LEVEL=WARNING  # Instead of DEBUG

# Restart agent
```

**Log file too large**:
```bash
# Archive old logs
tar -czf logs/sprint-agent-$(date +%Y%m%d).tar.gz logs/sprint-agent.log
> logs/sprint-agent.log  # Clear log file

# Or use log rotation (already configured)
```

---

## Debug Mode

### Enable Debug Logging

```bash
LOG_LEVEL=DEBUG python -m sprint_tracking_agent.main
```

### Enable Verbose Output

```bash
python -m sprint_tracking_agent.main -v
```

### Run Tests

```bash
# Run all tests
python -m pytest tests/ -v

# Run specific test
python -m pytest tests/unit/test_jira_client.py -v

# Run with coverage
python -m pytest tests/ --cov=src --cov-report=html
```

---

## Getting Help

### Collect Debug Information

```bash
# Create debug bundle
mkdir debug-bundle
cp logs/sprint-agent.log debug-bundle/
cp .env debug-bundle/  # Remove sensitive data first!
python -m pytest tests/ -v > debug-bundle/test-results.txt
ps aux | grep sprint > debug-bundle/process-info.txt
free -h > debug-bundle/memory-info.txt
df -h > debug-bundle/disk-info.txt

# Zip and share
tar -czf debug-bundle.tar.gz debug-bundle/
```

### Contact Support

Include:
1. Debug bundle
2. Error message
3. Steps to reproduce
4. Expected vs actual behavior
5. Environment (OS, Python version, etc.)

---

## Performance Tuning

### Optimize for Speed

```bash
# Reduce fetch frequency
FETCH_INTERVAL=120

# Reduce number of boards
JIRA_BOARD_IDS=PROJ1,PROJ2

# Increase retry delay
RETRY_DELAY=2
```

### Optimize for Reliability

```bash
# Increase retry count
MAX_RETRIES=5

# Increase timeout
REQUEST_TIMEOUT=30

# Enable fallback handlers
ENABLE_FALLBACK=true
```

### Optimize for Cost

```bash
# Reduce API calls
FETCH_INTERVAL=180  # 3 hours

# Batch operations
BATCH_SIZE=50

# Cache results
CACHE_TTL=3600  # 1 hour
```

---

## Monitoring Checklist

Daily:
- [ ] Check logs for errors
- [ ] Verify reports posted to Slack
- [ ] Check error rate

Weekly:
- [ ] Review performance metrics
- [ ] Check memory usage
- [ ] Verify all boards being monitored

Monthly:
- [ ] Update dependencies
- [ ] Review and optimize configuration
- [ ] Archive old logs

---

## Additional Resources

- [Component Documentation](COMPONENT_DOCUMENTATION.md)
- [Deployment Guide](DEPLOYMENT_GUIDE.md)
- [API Documentation](API_DOCUMENTATION.md)
- [Architecture Documentation](ARCHITECTURE_DOCUMENTATION.md)
