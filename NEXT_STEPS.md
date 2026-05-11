# Next Steps: Phase 2 - Data Collection Layer

## Overview

Phase 2 focuses on implementing the Jira API client that fetches sprint data. This is the foundation for all downstream analysis and reporting.

## Tasks to Complete

### Task 3.1: Implement Jira API Client with Authentication
**Duration**: 1 day
**Complexity**: Medium

**What to Build**:
- JiraClient class with token-based authentication
- Secure token handling (never log tokens)
- Error handling for 401 Unauthorized and 429 rate limit responses
- Connection pooling for efficiency

**Key Methods**:
```python
class JiraClient:
    def __init__(self, url: str, token: str)
    def fetch_active_sprint(self, board_id: str) -> dict
    def fetch_sprint_issues(self, sprint_id: str) -> List[dict]
    def fetch_issue_history(self, issue_key: str) -> List[dict]
    def fetch_team_capacity(self, sprint_id: str) -> Dict[str, TeamMember]
```

**Files to Create**:
- `src/data_collection/jira_client.py`
- `tests/unit/test_jira_client.py`

**Testing**:
- Mock Jira API responses
- Test error handling (401, 429, 5xx)
- Test retry logic
- Test token sanitization

### Task 3.2: Implement Sprint Fetching
**Duration**: 0.5 days
**Complexity**: Low

**Jira API Endpoint**:
```
GET /rest/api/3/board/{boardId}/sprint
```

**What to Fetch**:
- Sprint ID, name, start date, end date
- Sprint state (ACTIVE, CLOSED, FUTURE)
- Sprint goal

**Expected Response**:
```json
{
  "values": [
    {
      "id": 1,
      "name": "Sprint 1",
      "startDate": "2024-01-01T00:00:00Z",
      "endDate": "2024-01-14T23:59:59Z",
      "state": "ACTIVE"
    }
  ]
}
```

### Task 3.3: Implement Issue Fetching
**Duration**: 1 day
**Complexity**: Medium

**Jira API Endpoint**:
```
GET /rest/api/3/search?jql=sprint={sprintId}
```

**Required Fields**:
- key, summary, status, assignee
- story_points (customfield_10000 or similar)
- labels, created, updated
- priority, issue type

**Handling Pagination**:
- Use `startAt` and `maxResults` parameters
- Fetch all pages until complete

### Task 3.4: Error Handling and Retry Logic
**Duration**: 0.5 days
**Complexity**: Low

**Error Scenarios**:
- 401 Unauthorized: Log error without token, alert operator
- 429 Rate Limit: Exponential backoff (1s, 2s, 4s, 8s max)
- 5xx Server Error: Retry with exponential backoff
- Connection timeout: Retry with exponential backoff

**Use the retry utility**:
```python
from src.utils.retry import retry_with_backoff

result = retry_with_backoff(
    func=lambda: self._fetch_data(url),
    max_retries=3,
    backoff_factor=2.0,
    initial_delay=1.0,
)
```

### Task 3.5: Multi-Board Data Fetching
**Duration**: 0.5 days
**Complexity**: Low

**What to Implement**:
- Fetch data for multiple boards independently
- Ensure one board's failure doesn't block others
- Process boards in parallel (using ThreadPoolExecutor)

**Example**:
```python
def fetch_all_boards(self, board_ids: List[str]) -> Dict[str, Sprint]:
    with ThreadPoolExecutor(max_workers=5) as executor:
        futures = {
            executor.submit(self.fetch_active_sprint, board_id): board_id
            for board_id in board_ids
        }
        results = {}
        for future in as_completed(futures):
            board_id = futures[future]
            try:
                results[board_id] = future.result()
            except Exception as e:
                logger.error(f"Failed to fetch board {board_id}", error=str(e))
        return results
```

## Implementation Checklist

- [ ] Create `src/data_collection/` directory
- [ ] Create `src/data_collection/__init__.py`
- [ ] Implement `src/data_collection/jira_client.py`
- [ ] Create `tests/unit/test_jira_client.py`
- [ ] Test with mocked Jira API responses
- [ ] Test error handling and retry logic
- [ ] Test multi-board fetching
- [ ] Verify token sanitization in logs
- [ ] Run all tests: `pytest tests/unit/test_jira_client.py -v`
- [ ] Check code coverage: `pytest tests/unit/test_jira_client.py --cov=src/data_collection`

## Key Implementation Details

### Authentication
```python
headers = {
    "Authorization": f"Bearer {self.token}",
    "Content-Type": "application/json",
}
```

### Handling Missing Fields
```python
story_points = issue.get("fields", {}).get("customfield_10000", 0) or 0
assignee = issue.get("fields", {}).get("assignee", {}).get("displayName", "Unknown")
```

### Converting Jira Data to Models
```python
from src.models import Sprint, Issue, IssueStatus

sprint = Sprint(
    id=jira_sprint["id"],
    name=jira_sprint["name"],
    board_id=board_id,
    start_date=datetime.fromisoformat(jira_sprint["startDate"]),
    end_date=datetime.fromisoformat(jira_sprint["endDate"]),
    state=SprintState(jira_sprint["state"]),
    issues=[],
)
```

## Testing Strategy

### Unit Tests
```python
def test_fetch_active_sprint_success(mock_jira_client):
    """Test successful sprint fetch."""
    sprint = mock_jira_client.fetch_active_sprint("TEST")
    assert sprint["id"] == "1"
    assert sprint["name"] == "Sprint 1"

def test_fetch_sprint_issues_with_pagination(mock_jira_client):
    """Test fetching issues with pagination."""
    issues = mock_jira_client.fetch_sprint_issues("1")
    assert len(issues) > 0

def test_retry_on_rate_limit(mock_jira_client):
    """Test retry on 429 rate limit."""
    # Mock 429 response, then success
    # Verify retry happened

def test_token_never_logged(caplog):
    """Test that token is never logged."""
    client = JiraClient("https://test.atlassian.net", "secret-token")
    # Perform operations
    assert "secret-token" not in caplog.text
```

### Integration Tests (Phase 3)
- Test with real Jira API (staging environment)
- Test multi-board scenarios
- Test error recovery

## Performance Targets

- Fetch single sprint: <5 seconds
- Fetch 50 issues: <10 seconds
- Multi-board fetch (5 boards): <30 seconds
- Memory usage: <100 MB

## Security Checklist

- [ ] Token loaded from environment only
- [ ] Token never logged or displayed
- [ ] Token only in Authorization header
- [ ] Error messages don't expose token
- [ ] HTTPS only (no HTTP)
- [ ] Request timeout set (30 seconds)

## Resources

- [Jira REST API Documentation](https://developer.atlassian.com/cloud/jira/rest/v3/)
- [Jira API Authentication](https://developer.atlassian.com/cloud/jira/rest/v3/intro/#authentication)
- [Jira Search API](https://developer.atlassian.com/cloud/jira/rest/v3/api-group-issue-search/)

## Questions to Ask

1. What custom fields does your Jira instance use for story points?
2. What are your Jira workflow statuses? (e.g., "To Do", "In Progress", "Done")
3. Do you have any custom issue types beyond Story, Task, Bug?
4. What's your Jira API rate limit?

## Estimated Timeline

- Task 3.1: 1 day
- Task 3.2: 0.5 days
- Task 3.3: 1 day
- Task 3.4: 0.5 days
- Task 3.5: 0.5 days
- **Total Phase 2**: 3-4 days

---

**Ready to start Phase 2?** Begin with Task 3.1: Implement Jira API Client
