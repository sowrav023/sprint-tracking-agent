"""
Unit tests for JiraClient (src/data_collection/jira_client.py).

Drop this in as tests/unit/test_jira_client.py.
Adjust the import path below once jira_client.py lives in the repo.
"""
from src.models import SprintState
import logging
import requests

import pytest
import responses  # pip install responses (or swap for requests-mock)

from requests.auth import HTTPBasicAuth


from src.data_collection.jira_client import (
    JiraAuthError,
    JiraClient,
    JiraRateLimitError,
    JiraServerError,
)

BASE_URL = "https://test.atlassian.net"
TOKEN = "super-secret-token"

@pytest.fixture
def client():
    return JiraClient(
        url=BASE_URL,
        email="test@example.com",
        token=TOKEN,
    )

def test_jira_uses_basic_authentication(client):
    assert isinstance(client.session.auth, HTTPBasicAuth)
    assert client.session.auth.username == "test@example.com"
    assert client.session.auth.password == TOKEN
    assert "Authorization" not in client.session.headers

@responses.activate
def test_fetch_active_sprint_success(client):
    responses.add(
        responses.GET,
        f"{BASE_URL}/rest/agile/1.0/board/PROJ/sprint",
        json={
            "values": [{
                "id": 1,
                "name": "Sprint 1",
                "state": "active",
                "startDate": "2026-12-01T00:00:00.000Z",
                "endDate": "2026-12-14T00:00:00.000Z",
            }]
        },
        status=200,
    )

    sprint = client.fetch_active_sprint(
        "PROJ",
        include_issues=False,
    )

    assert sprint.id == "1"
    assert sprint.name == "Sprint 1"
    assert sprint.state == SprintState.ACTIVE

@responses.activate
def test_fetch_active_sprint_none_when_no_active_sprint(client):
    responses.add(
        responses.GET,
        f"{BASE_URL}/rest/agile/1.0/board/PROJ/sprint",
        json={"values": []},
        status=200,
    )
    assert client.fetch_active_sprint("PROJ") is None


@responses.activate
def test_fetch_sprint_issues_with_pagination(client):
    page_1 = {
        "issues": [
            {"key": "PROJ-1", "fields": {"summary": "A", "status": {"name": "To Do"}}},
            {"key": "PROJ-2", "fields": {"summary": "B", "status": {"name": "To Do"}}},
        ],
        "nextPageToken": "page-2-token",
    }

    page_2 = {
        "issues": [
            {"key": "PROJ-3", "fields": {"summary": "C", "status": {"name": "Done"}}},
        ],
    }

    responses.add(
        responses.GET,
        f"{BASE_URL}/rest/api/3/search/jql",
        json=page_1,
        status=200,
    )

    responses.add(
        responses.GET,
        f"{BASE_URL}/rest/api/3/search/jql",
        json=page_2,
        status=200,
    )

    issues = client.fetch_sprint_issues("1", page_size=2)

    assert len(issues) == 3
    assert [i["key"] for i in issues] == ["PROJ-1", "PROJ-2", "PROJ-3"]
    assert issues[2]["status"] == "Done"


@responses.activate
def test_fetch_sprint_issues_story_points_extraction(client):
    responses.add(
        responses.GET,
        f"{BASE_URL}/rest/api/3/search/jql",
        json={
            "issues": [
                {
                    "key": "PROJ-1",
                    "fields": {
                        "summary": "Story",
                        "status": {"name": "In Progress"},
                        "customfield_10016": 5,
                        "assignee": {
                            "displayName": "Jane Doe",
                            "accountId": "abc123",
                        },
                    },
                }
            ],
        },
        status=200,
    )

    issues = client.fetch_sprint_issues("1")

    assert len(issues) == 1
    assert issues[0]["story_points"] == 5
    assert issues[0]["assignee"] == "Jane Doe"

@responses.activate
def test_fetch_issue_comments_with_pagination(client):
    responses.add(
        responses.GET,
        f"{BASE_URL}/rest/api/3/issue/PROJ-1/comment",
        json={
            "startAt": 0,
            "maxResults": 2,
            "total": 3,
            "comments": [
                {"id": "1", "body": "Blocked by API dependency"},
                {"id": "2", "body": "Waiting for QA"},
            ],
        },
        status=200,
    )

    responses.add(
        responses.GET,
        f"{BASE_URL}/rest/api/3/issue/PROJ-1/comment",
        json={
            "startAt": 2,
            "maxResults": 2,
            "total": 3,
            "comments": [
                {"id": "3", "body": "Fix completed"},
            ],
        },
        status=200,
    )

    comments = client.fetch_issue_comments("PROJ-1", page_size=2)

    assert len(comments) == 3
    assert [comment["id"] for comment in comments] == ["1", "2", "3"]


@responses.activate
def test_fetch_issue_comments_when_no_comments(client):
    responses.add(
        responses.GET,
        f"{BASE_URL}/rest/api/3/issue/PROJ-1/comment",
        json={
            "startAt": 0,
            "maxResults": 100,
            "total": 0,
            "comments": [],
        },
        status=200,
    )

    comments = client.fetch_issue_comments("PROJ-1")

    assert comments == []


@responses.activate
def test_auth_error_raises_jira_auth_error(client):
    responses.add(
        responses.GET,
        f"{BASE_URL}/rest/agile/1.0/board/PROJ/sprint",
        json={"errorMessages": ["Unauthorized"]},
        status=401,
    )
    with pytest.raises(JiraAuthError):
        client.fetch_active_sprint("PROJ")


@responses.activate
def test_retry_on_rate_limit_then_success(client):
    responses.add(
        responses.GET,
        f"{BASE_URL}/rest/agile/1.0/board/PROJ/sprint",
        json={"errorMessages": ["Rate limited"]},
        status=429,
        headers={"Retry-After": "0"},
    )

    responses.add(
        responses.GET,
        f"{BASE_URL}/rest/agile/1.0/board/PROJ/sprint",
        json={
            "values": [{
                "id": 1,
                "name": "Sprint 1",
                "state": "active",
                "startDate": "2026-12-01T00:00:00.000Z",
                "endDate": "2026-12-14T00:00:00.000Z",
            }]
        },
        status=200,
    )

    sprint = client.fetch_active_sprint(
        "PROJ",
        include_issues=False,
    )

    assert sprint.id == "1"
    assert sprint.name == "Sprint 1"
    assert sprint.state == SprintState.ACTIVE


@responses.activate
def test_rate_limit_exhausted_raises(client):
    for _ in range(client.max_retries + 1):
        responses.add(
            responses.GET,
            f"{BASE_URL}/rest/agile/1.0/board/PROJ/sprint",
            status=429,
            headers={"Retry-After": "0"},
        )
    with pytest.raises(JiraRateLimitError):
        client.fetch_active_sprint("PROJ")


@responses.activate
def test_server_error_retries_then_raises(client):
    for _ in range(client.max_retries + 1):
        responses.add(
            responses.GET,
            f"{BASE_URL}/rest/agile/1.0/board/PROJ/sprint",
            status=503,
        )
    with pytest.raises(JiraServerError):
        client.fetch_active_sprint("PROJ")


@responses.activate
def test_multi_board_fetch_isolates_failures(client):
    responses.add(
        responses.GET,
        f"{BASE_URL}/rest/agile/1.0/board/GOOD/sprint",
        json={
            "values": [{
                "id": 1,
                "name": "Sprint 1",
                "state": "active",
                "startDate": "2026-12-01T00:00:00.000Z",
                "endDate": "2026-12-14T00:00:00.000Z"
            }]
        },
        status=200,
    )

    for _ in range(client.max_retries + 1):
        responses.add(
            responses.GET,
            f"{BASE_URL}/rest/agile/1.0/board/BAD/sprint",
            json={"errorMessages": ["Server error"]},
            status=500,
        )

    results = client.fetch_all_boards(
        ["GOOD", "BAD"],
        max_workers=2,
        include_issues=False,
    )

    assert results["GOOD"] is not None
    assert results["GOOD"].id == "1"
    assert results["GOOD"].name == "Sprint 1"

    assert results["BAD"] is None

@responses.activate
def test_worker_session_is_closed_after_board_fetch(client, monkeypatch):
    closed_sessions = []

    original_close = requests.Session.close

    def track_close(session):
        closed_sessions.append(session)
        original_close(session)

    monkeypatch.setattr(
        requests.Session,
        "close",
        track_close,
    )

    responses.add(
        responses.GET,
        f"{BASE_URL}/rest/agile/1.0/board/GOOD/sprint",
        json={
            "values": [{
                "id": 1,
                "name": "Sprint 1",
                "state": "active",
                "startDate": "2026-12-01T00:00:00.000Z",
                "endDate": "2026-12-14T00:00:00.000Z",
            }]
        },
        status=200,
    )

    results = client.fetch_all_boards(
        ["GOOD"],
        max_workers=1,
        include_issues=False,
    )

    assert results["GOOD"] is not None
    assert len(closed_sessions) == 1

@responses.activate
def test_worker_session_is_closed_after_failed_board_fetch(client, monkeypatch):
    closed_sessions = []

    original_close = requests.Session.close

    def track_close(session):
        closed_sessions.append(session)
        original_close(session)

    monkeypatch.setattr(
        requests.Session,
        "close",
        track_close,
    )

    responses.add(
        responses.GET,
        f"{BASE_URL}/rest/agile/1.0/board/BAD/sprint",
        json={"errorMessages": ["Unauthorized"]},
        status=401,
    )

    results = client.fetch_all_boards(
        ["BAD"],
        max_workers=1,
        include_issues=False,
    )

    assert results["BAD"] is None
    assert len(closed_sessions) == 1

def test_https_required():
    with pytest.raises(ValueError):
        JiraClient("http://insecure.atlassian.net", TOKEN)


def test_token_required():
    with pytest.raises(ValueError):
        JiraClient(BASE_URL, "")


@responses.activate
def test_token_never_logged(client, caplog):
    caplog.set_level(logging.DEBUG)
    responses.add(
        responses.GET,
        f"{BASE_URL}/rest/agile/1.0/board/PROJ/sprint",
        status=401,
    )
    with pytest.raises(JiraAuthError):
        client.fetch_active_sprint("PROJ")
    assert TOKEN not in caplog.text

@responses.activate
def test_retry_on_connection_timeout_then_success(client, monkeypatch):
    import requests

    sleep_calls = []
    monkeypatch.setattr(
        "src.data_collection.jira_client.time.sleep",
        lambda delay: sleep_calls.append(delay),
    )

    responses.add(
        responses.GET,
        f"{BASE_URL}/rest/agile/1.0/board/PROJ/sprint",
        body=requests.exceptions.Timeout("Temporary timeout"),
    )

    responses.add(
        responses.GET,
        f"{BASE_URL}/rest/agile/1.0/board/PROJ/sprint",
        json={
    "values": [{
        "id": 1,
        "name": "Sprint 1",
        "state": "active",
        "startDate": "2026-12-01T09:00:00.000Z",
        "endDate": "2026-12-14T18:00:00.000Z",
        "originBoardId": 1
    }]
        },
        status=200,
    )

    sprint = client.fetch_active_sprint(
        "PROJ",
        include_issues=False,
    )

    assert sprint.id == "1"
    assert len(sleep_calls) == 1

@responses.activate
def test_rate_limit_respects_retry_after(client, monkeypatch):
    sleep_calls = []

    monkeypatch.setattr(
        "src.data_collection.jira_client.time.sleep",
        lambda delay: sleep_calls.append(delay),
    )

    responses.add(
        responses.GET,
        f"{BASE_URL}/rest/agile/1.0/board/PROJ/sprint",
        json={},
        status=429,
        headers={"Retry-After": "5"},
    )

    responses.add(
        responses.GET,
        f"{BASE_URL}/rest/agile/1.0/board/PROJ/sprint",
        json={
            "values": [{
                "id": 1,
                "name": "Sprint 1",
                "state": "active",
                "startDate": "2026-12-01T09:00:00.000Z",
                "endDate": "2026-12-14T18:00:00.000Z",
                "originBoardId": 1,
            }]
        },
        status=200,
    )

    sprint = client.fetch_active_sprint("PROJ", include_issues=False)

    assert sprint.id == "1"
    assert sleep_calls == [5.0]

def test_each_thread_gets_its_own_session(client):
    import threading

    sessions = []
    lock = threading.Lock()
    barrier = threading.Barrier(2)

    def get_session():
        barrier.wait()
        session = client._get_session()

        with lock:
            sessions.append(session)

        client._close_thread_session()

    threads = [
        threading.Thread(target=get_session)
        for _ in range(2)
    ]

    for thread in threads:
        thread.start()

    for thread in threads:
        thread.join()

    assert len(sessions) == 2
    assert sessions[0] is not sessions[1]
    assert sessions[0] is not None
    assert sessions[1] is not None

def test_close_closes_main_session(client):
    session = client.session

    client.close()

    assert session is not None
    assert client.session is None