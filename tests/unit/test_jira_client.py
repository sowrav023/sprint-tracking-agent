"""Tests for Jira API client."""

from datetime import datetime, timedelta
from unittest.mock import MagicMock, patch

import pytest
import requests

from src.data_collection.jira_client import JiraClient
from src.models import IssueStatus, Sprint, SprintState


class TestJiraClientInitialization:
    """Test JiraClient initialization."""

    def test_jira_client_creation(self):
        """Test creating a Jira client."""
        client = JiraClient(
            url="https://test.atlassian.net",
            token="test-token",
        )
        assert client.url == "https://test.atlassian.net"
        assert client.timeout == 30
        assert client.max_retries == 3

    def test_jira_client_url_normalization(self):
        """Test URL normalization (remove trailing slash)."""
        client = JiraClient(
            url="https://test.atlassian.net/",
            token="test-token",
        )
        assert client.url == "https://test.atlassian.net"

    def test_jira_client_custom_timeout(self):
        """Test custom timeout configuration."""
        client = JiraClient(
            url="https://test.atlassian.net",
            token="test-token",
            timeout=60,
        )
        assert client.timeout == 60

    def test_jira_client_session_created(self):
        """Test that session is created."""
        client = JiraClient(
            url="https://test.atlassian.net",
            token="test-token",
        )
        assert client.session is not None
        assert isinstance(client.session, requests.Session)


class TestJiraClientHeaders:
    """Test Jira client header generation."""

    def test_get_headers_includes_authorization(self):
        """Test that headers include authorization."""
        client = JiraClient(
            url="https://test.atlassian.net",
            token="test-token",
        )
        headers = client._get_headers()
        assert "Authorization" in headers
        assert headers["Authorization"] == "Bearer test-token"

    def test_get_headers_includes_content_type(self):
        """Test that headers include content type."""
        client = JiraClient(
            url="https://test.atlassian.net",
            token="test-token",
        )
        headers = client._get_headers()
        assert headers["Content-Type"] == "application/json"


class TestJiraClientParsing:
    """Test Jira data parsing."""

    def test_parse_sprint(self):
        """Test parsing sprint data."""
        client = JiraClient(
            url="https://test.atlassian.net",
            token="test-token",
        )

        sprint_data = {
            "id": 1,
            "name": "Sprint 1",
            "startDate": "2024-01-01T00:00:00.000+0000",
            "endDate": "2024-01-14T23:59:59.000+0000",
            "state": "ACTIVE",
            "goal": "Complete core features",
        }

        sprint = client._parse_sprint(sprint_data, "TEST")

        assert sprint.id == "1"
        assert sprint.name == "Sprint 1"
        assert sprint.board_id == "TEST"
        assert sprint.state == SprintState.ACTIVE
        assert sprint.goal == "Complete core features"

    def test_parse_issue(self):
        """Test parsing issue data."""
        client = JiraClient(
            url="https://test.atlassian.net",
            token="test-token",
        )

        issue_data = {
            "key": "TEST-1",
            "fields": {
                "summary": "Test issue",
                "status": {"name": "In Progress"},
                "assignee": {"displayName": "John Doe"},
                "customfield_10000": 5,
                "labels": ["backend", "urgent"],
                "issuetype": {"name": "Story"},
                "priority": {"name": "High"},
                "created": "2024-01-01T00:00:00.000+0000",
                "updated": "2024-01-08T12:00:00.000+0000",
            },
            "changelog": {"histories": []},
        }

        issue = client._parse_issue(issue_data)

        assert issue.key == "TEST-1"
        assert issue.summary == "Test issue"
        assert issue.status == IssueStatus.IN_PROGRESS
        assert issue.assignee == "John Doe"
        assert issue.story_points == 5
        assert "backend" in issue.labels

    def test_parse_issue_with_no_assignee(self):
        """Test parsing issue with no assignee."""
        client = JiraClient(
            url="https://test.atlassian.net",
            token="test-token",
        )

        issue_data = {
            "key": "TEST-1",
            "fields": {
                "summary": "Unassigned issue",
                "status": {"name": "To Do"},
                "assignee": None,
                "customfield_10000": 0,
                "labels": [],
                "issuetype": {"name": "Task"},
                "priority": {"name": "Medium"},
                "created": "2024-01-01T00:00:00.000+0000",
                "updated": "2024-01-08T12:00:00.000+0000",
            },
            "changelog": {"histories": []},
        }

        issue = client._parse_issue(issue_data)

        assert issue.assignee is None
        assert issue.story_points == 0

    def test_parse_status_mapping(self):
        """Test status name to enum mapping."""
        client = JiraClient(
            url="https://test.atlassian.net",
            token="test-token",
        )

        assert client._parse_status("To Do") == IssueStatus.TODO
        assert client._parse_status("In Progress") == IssueStatus.IN_PROGRESS
        assert client._parse_status("Done") == IssueStatus.DONE
        assert client._parse_status("Blocked") == IssueStatus.BLOCKED

    def test_parse_status_case_insensitive(self):
        """Test status parsing is case-insensitive."""
        client = JiraClient(
            url="https://test.atlassian.net",
            token="test-token",
        )

        assert client._parse_status("in progress") == IssueStatus.IN_PROGRESS
        assert client._parse_status("IN PROGRESS") == IssueStatus.IN_PROGRESS

    def test_parse_status_unknown_defaults_to_todo(self):
        """Test unknown status defaults to TODO."""
        client = JiraClient(
            url="https://test.atlassian.net",
            token="test-token",
        )

        assert client._parse_status("Unknown Status") == IssueStatus.TODO

    def test_parse_datetime(self):
        """Test datetime parsing."""
        client = JiraClient(
            url="https://test.atlassian.net",
            token="test-token",
        )

        # Test with timezone
        dt = client._parse_datetime("2024-01-15T09:30:00.000+0000")
        assert dt.year == 2024
        assert dt.month == 1
        assert dt.day == 15

        # Test with Z timezone
        dt = client._parse_datetime("2024-01-15T09:30:00.000Z")
        assert dt.year == 2024

    def test_parse_datetime_invalid(self):
        """Test parsing invalid datetime returns current time."""
        client = JiraClient(
            url="https://test.atlassian.net",
            token="test-token",
        )

        dt = client._parse_datetime("invalid-date")
        # Should return a datetime close to now
        assert isinstance(dt, datetime)
        assert (datetime.utcnow() - dt).total_seconds() < 1


class TestJiraClientRequests:
    """Test Jira API requests."""

    @patch("src.data_collection.jira_client.requests.Session.request")
    def test_make_request_success(self, mock_request):
        """Test successful API request."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"success": True}
        mock_request.return_value = mock_response

        client = JiraClient(
            url="https://test.atlassian.net",
            token="test-token",
        )

        result = client._make_request("GET", "/rest/api/3/test")

        assert result == {"success": True}
        mock_request.assert_called_once()

    @patch("src.data_collection.jira_client.requests.Session.request")
    def test_make_request_authentication_error(self, mock_request):
        """Test authentication error handling."""
        mock_response = MagicMock()
        mock_response.status_code = 401
        mock_request.return_value = mock_response

        client = JiraClient(
            url="https://test.atlassian.net",
            token="invalid-token",
        )

        with pytest.raises(requests.exceptions.HTTPError):
            client._make_request("GET", "/rest/api/3/test")

    @patch("src.data_collection.jira_client.requests.Session.request")
    def test_make_request_rate_limit(self, mock_request):
        """Test rate limit handling."""
        mock_response = MagicMock()
        mock_response.status_code = 429
        mock_response.headers = {"Retry-After": "60"}
        mock_request.return_value = mock_response

        client = JiraClient(
            url="https://test.atlassian.net",
            token="test-token",
        )

        with pytest.raises(requests.exceptions.HTTPError):
            client._make_request("GET", "/rest/api/3/test")

    @patch("src.data_collection.jira_client.requests.Session.request")
    def test_make_request_timeout(self, mock_request):
        """Test timeout handling."""
        mock_request.side_effect = requests.exceptions.Timeout()

        client = JiraClient(
            url="https://test.atlassian.net",
            token="test-token",
        )

        with pytest.raises(requests.exceptions.Timeout):
            client._make_request("GET", "/rest/api/3/test")

    @patch("src.data_collection.jira_client.requests.Session.request")
    def test_make_request_connection_error(self, mock_request):
        """Test connection error handling."""
        mock_request.side_effect = requests.exceptions.ConnectionError()

        client = JiraClient(
            url="https://test.atlassian.net",
            token="test-token",
        )

        with pytest.raises(requests.exceptions.ConnectionError):
            client._make_request("GET", "/rest/api/3/test")


class TestJiraClientFetchSprint:
    """Test sprint fetching."""

    @patch("src.data_collection.jira_client.JiraClient._make_request")
    def test_fetch_active_sprint_success(self, mock_request):
        """Test successful sprint fetch."""
        mock_request.return_value = {
            "values": [
                {
                    "id": 1,
                    "name": "Sprint 1",
                    "startDate": "2024-01-01T00:00:00.000+0000",
                    "endDate": "2024-01-14T23:59:59.000+0000",
                    "state": "ACTIVE",
                }
            ]
        }

        client = JiraClient(
            url="https://test.atlassian.net",
            token="test-token",
        )

        sprint = client.fetch_active_sprint("TEST")

        assert sprint is not None
        assert sprint.id == "1"
        assert sprint.name == "Sprint 1"
        assert sprint.board_id == "TEST"

    @patch("src.data_collection.jira_client.JiraClient._make_request")
    def test_fetch_active_sprint_no_active_sprint(self, mock_request):
        """Test when no active sprint exists."""
        mock_request.return_value = {"values": []}

        client = JiraClient(
            url="https://test.atlassian.net",
            token="test-token",
        )

        sprint = client.fetch_active_sprint("TEST")

        assert sprint is None

    @patch("src.data_collection.jira_client.JiraClient._make_request")
    def test_fetch_active_sprint_api_error(self, mock_request):
        """Test API error during sprint fetch."""
        mock_request.side_effect = requests.exceptions.HTTPError()

        client = JiraClient(
            url="https://test.atlassian.net",
            token="test-token",
        )

        with pytest.raises(requests.exceptions.HTTPError):
            client.fetch_active_sprint("TEST")


class TestJiraClientFetchIssues:
    """Test issue fetching."""

    @patch("src.data_collection.jira_client.JiraClient._make_request")
    def test_fetch_sprint_issues_success(self, mock_request):
        """Test successful issue fetch."""
        mock_request.return_value = {
            "issues": [
                {
                    "key": "TEST-1",
                    "fields": {
                        "summary": "Test issue",
                        "status": {"name": "In Progress"},
                        "assignee": {"displayName": "John Doe"},
                        "customfield_10000": 5,
                        "labels": [],
                        "issuetype": {"name": "Story"},
                        "priority": {"name": "High"},
                        "created": "2024-01-01T00:00:00.000+0000",
                        "updated": "2024-01-08T12:00:00.000+0000",
                    },
                    "changelog": {"histories": []},
                }
            ]
        }

        client = JiraClient(
            url="https://test.atlassian.net",
            token="test-token",
        )

        issues = client.fetch_sprint_issues("1", "TEST")

        assert len(issues) == 1
        assert issues[0].key == "TEST-1"

    @patch("src.data_collection.jira_client.JiraClient._make_request")
    def test_fetch_sprint_issues_pagination(self, mock_request):
        """Test issue fetching with pagination."""
        # First call returns 50 issues, second call returns 10 issues
        mock_request.side_effect = [
            {
                "issues": [
                    {
                        "key": f"TEST-{i}",
                        "fields": {
                            "summary": f"Issue {i}",
                            "status": {"name": "To Do"},
                            "assignee": None,
                            "customfield_10000": 0,
                            "labels": [],
                            "issuetype": {"name": "Task"},
                            "priority": {"name": "Medium"},
                            "created": "2024-01-01T00:00:00.000+0000",
                            "updated": "2024-01-08T12:00:00.000+0000",
                        },
                        "changelog": {"histories": []},
                    }
                    for i in range(50)
                ]
            },
            {
                "issues": [
                    {
                        "key": f"TEST-{i}",
                        "fields": {
                            "summary": f"Issue {i}",
                            "status": {"name": "To Do"},
                            "assignee": None,
                            "customfield_10000": 0,
                            "labels": [],
                            "issuetype": {"name": "Task"},
                            "priority": {"name": "Medium"},
                            "created": "2024-01-01T00:00:00.000+0000",
                            "updated": "2024-01-08T12:00:00.000+0000",
                        },
                        "changelog": {"histories": []},
                    }
                    for i in range(50, 60)
                ]
            },
        ]

        client = JiraClient(
            url="https://test.atlassian.net",
            token="test-token",
        )

        issues = client.fetch_sprint_issues("1", "TEST")

        assert len(issues) == 60
        assert mock_request.call_count == 2

    @patch("src.data_collection.jira_client.JiraClient._make_request")
    def test_fetch_sprint_issues_api_error(self, mock_request):
        """Test API error during issue fetch."""
        mock_request.side_effect = requests.exceptions.HTTPError()

        client = JiraClient(
            url="https://test.atlassian.net",
            token="test-token",
        )

        with pytest.raises(requests.exceptions.HTTPError):
            client.fetch_sprint_issues("1", "TEST")


class TestJiraClientFetchAllBoards:
    """Test multi-board fetching."""

    @patch("src.data_collection.jira_client.JiraClient.fetch_active_sprint")
    def test_fetch_all_boards_success(self, mock_fetch):
        """Test successful multi-board fetch."""
        sprint1 = Sprint(
            id="1",
            name="Sprint 1",
            board_id="TEST",
            start_date=datetime.utcnow(),
            end_date=datetime.utcnow() + timedelta(days=14),
            state=SprintState.ACTIVE,
        )
        sprint2 = Sprint(
            id="2",
            name="Sprint 2",
            board_id="PROJ",
            start_date=datetime.utcnow(),
            end_date=datetime.utcnow() + timedelta(days=14),
            state=SprintState.ACTIVE,
        )

        mock_fetch.side_effect = [sprint1, sprint2]

        client = JiraClient(
            url="https://test.atlassian.net",
            token="test-token",
        )

        results = client.fetch_all_boards(["TEST", "PROJ"])

        assert len(results) == 2
        assert results["TEST"] == sprint1
        assert results["PROJ"] == sprint2

    @patch("src.data_collection.jira_client.JiraClient.fetch_active_sprint")
    def test_fetch_all_boards_partial_failure(self, mock_fetch):
        """Test multi-board fetch with partial failure."""
        sprint1 = Sprint(
            id="1",
            name="Sprint 1",
            board_id="TEST",
            start_date=datetime.utcnow(),
            end_date=datetime.utcnow() + timedelta(days=14),
            state=SprintState.ACTIVE,
        )

        mock_fetch.side_effect = [sprint1, Exception("API Error")]

        client = JiraClient(
            url="https://test.atlassian.net",
            token="test-token",
        )

        results = client.fetch_all_boards(["TEST", "PROJ"])

        assert results["TEST"] == sprint1
        assert results["PROJ"] is None
