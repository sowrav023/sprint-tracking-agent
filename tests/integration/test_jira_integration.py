"""Integration tests for Jira data collection."""

from unittest.mock import patch

import pytest

from src.data_collection.jira_client import JiraClient
from src.models import SprintState


class TestJiraIntegration:
    """Integration tests for Jira data collection."""

    @patch(
        "src.data_collection.jira_client.JiraClient._make_request"
    )
    def test_fetch_sprint_and_issues_workflow(
        self,
        mock_request,
    ):
        """Test complete workflow."""

        sprint_response = {
            "values": [
                {
                    "id": 1,
                    "name": "Sprint 1",
                    "startDate": (
                        "2024-01-01T00:00:00.000+0000"
                    ),
                    "endDate": (
                        "2024-01-14T23:59:59.000+0000"
                    ),
                    "state": "ACTIVE",
                    "goal": (
                        "Complete core features"
                    ),
                }
            ]
        }

        issues_response = {
            "issues": [
                {
                    "key": "TEST-1",
                    "fields": {
                        "summary": (
                            "Implement authentication"
                        ),
                        "status": {
                            "name": "In Progress"
                        },
                        "assignee": {
                            "displayName": "John Doe"
                        },
                        "customfield_10000": 8,
                        "labels": [
                            "backend",
                            "security",
                        ],
                        "issuetype": {
                            "name": "Story"
                        },
                        "priority": {
                            "name": "Highest"
                        },
                        "created": (
                            "2024-01-01T00:00:00.000+0000"
                        ),
                        "updated": (
                            "2024-01-08T12:00:00.000+0000"
                        ),
                    },
                    "changelog": {
                        "histories": []
                    },
                },
                {
                    "key": "TEST-2",
                    "fields": {
                        "summary": (
                            "Fix login bug"
                        ),
                        "status": {
                            "name": "Done"
                        },
                        "assignee": {
                            "displayName": "Jane Smith"
                        },
                        "customfield_10000": 3,
                        "labels": [
                            "bug",
                            "critical",
                        ],
                        "issuetype": {
                            "name": "Bug"
                        },
                        "priority": {
                            "name": "High"
                        },
                        "created": (
                            "2024-01-02T00:00:00.000+0000"
                        ),
                        "updated": (
                            "2024-01-08T10:00:00.000+0000"
                        ),
                    },
                    "changelog": {
                        "histories": []
                    },
                },
            ]
        }

        mock_request.side_effect = [
            sprint_response,
            issues_response,
        ]

        client = JiraClient(
            url="https://test.atlassian.net",
            email="test@example.com",
            token="test-token",
        )

        sprint = client.fetch_active_sprint(
            "TEST"
        )

        assert sprint is not None
        assert sprint.name == "Sprint 1"
        assert sprint.state == SprintState.ACTIVE

        # Issues are auto-loaded now
        assert len(sprint.issues) == 2

        assert sprint.issues[0].key == "TEST-1"
        assert sprint.issues[0].assignee == "John Doe"
        assert (
            sprint.issues[0].story_points
            == 8
        )

        assert sprint.issues[1].key == "TEST-2"
        assert sprint.issues[1].is_done()

    @patch(
        "src.data_collection.jira_client.JiraClient._make_request"
    )
    def test_multi_board_workflow(
        self,
        mock_request,
    ):
        """Test fetching sprints from multiple boards."""

        sprint_responses = [
            {
                "values": [
                    {
                        "id": 1,
                        "name": (
                            "Backend Sprint 1"
                        ),
                        "startDate": (
                            "2024-01-01T00:00:00.000+0000"
                        ),
                        "endDate": (
                            "2024-01-14T23:59:59.000+0000"
                        ),
                        "state": "ACTIVE",
                    }
                ]
            },
            {
                "values": [
                    {
                        "id": 2,
                        "name": (
                            "Frontend Sprint 1"
                        ),
                        "startDate": (
                            "2024-01-01T00:00:00.000+0000"
                        ),
                        "endDate": (
                            "2024-01-14T23:59:59.000+0000"
                        ),
                        "state": "ACTIVE",
                    }
                ]
            },
        ]

        mock_request.side_effect = (
            sprint_responses
        )

        client = JiraClient(
            url="https://test.atlassian.net",
            email="test@example.com",
            token="test-token",
        )

        results = client.fetch_all_boards(
            ["BACKEND", "FRONTEND"],
            max_workers=2,
            include_issues=False,
        )

        assert len(results) == 2

        assert (
            results["BACKEND"]
            is not None
        )

        assert (
            results["BACKEND"].name
            == "Backend Sprint 1"
        )

        assert (
            results["FRONTEND"]
            is not None
        )

        assert (
            results["FRONTEND"].name
            == "Frontend Sprint 1"
        )

    @patch(
        "src.data_collection.jira_client.JiraClient._make_request"
    )
    def test_sprint_with_mixed_issue_statuses(
        self,
        mock_request,
    ):
        """Test sprint with mixed issue statuses."""

        sprint_response = {
            "values": [
                {
                    "id": 1,
                    "name": "Sprint 1",
                    "startDate": (
                        "2024-01-01T00:00:00.000+0000"
                    ),
                    "endDate": (
                        "2024-01-14T23:59:59.000+0000"
                    ),
                    "state": "ACTIVE",
                }
            ]
        }

        issues_response = {
            "issues": [
                {
                    "key": "TEST-1",
                    "fields": {
                        "summary": "To Do issue",
                        "status": {
                            "name": "To Do"
                        },
                        "assignee": None,
                        "customfield_10000": 5,
                        "labels": [],
                        "issuetype": {
                            "name": "Story"
                        },
                        "priority": {
                            "name": "Medium"
                        },
                        "created": (
                            "2024-01-01T00:00:00.000+0000"
                        ),
                        "updated": (
                            "2024-01-08T12:00:00.000+0000"
                        ),
                    },
                    "changelog": {
                        "histories": []
                    },
                },
                {
                    "key": "TEST-2",
                    "fields": {
                        "summary": (
                            "In Progress issue"
                        ),
                        "status": {
                            "name": (
                                "In Progress"
                            )
                        },
                        "assignee": {
                            "displayName": "John"
                        },
                        "customfield_10000": 3,
                        "labels": [],
                        "issuetype": {
                            "name": "Task"
                        },
                        "priority": {
                            "name": "Medium"
                        },
                        "created": (
                            "2024-01-02T00:00:00.000+0000"
                        ),
                        "updated": (
                            "2024-01-08T12:00:00.000+0000"
                        ),
                    },
                    "changelog": {
                        "histories": []
                    },
                },
                {
                    "key": "TEST-3",
                    "fields": {
                        "summary": "Done issue",
                        "status": {
                            "name": "Done"
                        },
                        "assignee": {
                            "displayName": "Jane"
                        },
                        "customfield_10000": 8,
                        "labels": [],
                        "issuetype": {
                            "name": "Story"
                        },
                        "priority": {
                            "name": "High"
                        },
                        "created": (
                            "2024-01-03T00:00:00.000+0000"
                        ),
                        "updated": (
                            "2024-01-08T12:00:00.000+0000"
                        ),
                    },
                    "changelog": {
                        "histories": []
                    },
                },
                {
                    "key": "TEST-4",
                    "fields": {
                        "summary": (
                            "Blocked issue"
                        ),
                        "status": {
                            "name": "Blocked"
                        },
                        "assignee": {
                            "displayName": "Bob"
                        },
                        "customfield_10000": 5,
                        "labels": ["blocked"],
                        "issuetype": {
                            "name": "Bug"
                        },
                        "priority": {
                            "name": "Highest"
                        },
                        "created": (
                            "2024-01-04T00:00:00.000+0000"
                        ),
                        "updated": (
                            "2024-01-08T12:00:00.000+0000"
                        ),
                    },
                    "changelog": {
                        "histories": []
                    },
                },
            ]
        }

        mock_request.side_effect = [
            sprint_response,
            issues_response,
        ]

        client = JiraClient(
            url="https://test.atlassian.net",
            email="test@example.com",
            token="test-token",
        )

        sprint = client.fetch_active_sprint(
            "TEST"
        )

        assert (
            sprint.total_story_points()
            == 21
        )

        assert (
            sprint.completed_story_points()
            == 8
        )

        assert (
            sprint.completion_percentage()
            == pytest.approx(
                38.1,
                0.1,
            )
        )

        assert (
            sprint.issues[0].status.value
            == "TODO"
        )

        assert (
            sprint.issues[1].status.value
            == "IN_PROGRESS"
        )

        assert sprint.issues[2].is_done()

        assert (
            sprint.issues[3].is_blocked()
        )

    @patch(
        "src.data_collection.jira_client.JiraClient._make_request"
    )
    def test_sprint_with_no_issues(
        self,
        mock_request,
    ):
        """Test sprint with no issues."""

        sprint_response = {
            "values": [
                {
                    "id": 1,
                    "name": "Empty Sprint",
                    "startDate": (
                        "2024-01-01T00:00:00.000+0000"
                    ),
                    "endDate": (
                        "2024-01-14T23:59:59.000+0000"
                    ),
                    "state": "ACTIVE",
                }
            ]
        }

        issues_response = {
            "issues": []
        }

        mock_request.side_effect = [
            sprint_response,
            issues_response,
        ]

        client = JiraClient(
            url="https://test.atlassian.net",
            email="test@example.com",
            token="test-token",
        )

        sprint = client.fetch_active_sprint(
            "TEST"
        )

        assert len(sprint.issues) == 0

        assert (
            sprint.total_story_points()
            == 0
        )

        assert (
            sprint.completion_percentage()
            == 0.0
        )