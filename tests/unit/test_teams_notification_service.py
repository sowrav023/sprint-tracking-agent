
from datetime import datetime, timedelta
from unittest.mock import Mock

import pytest

from src.models import (
    Alert,
    AlertSeverity,
    AlertType,
    DailySummary,
    Retrospective,
    Sprint,
    SprintHealth,
    SprintState,
)
from src.services.teams_notification_service import (
    TeamsNotificationService,
)
from src.teams_integration.teams_message_queue import (
    TeamsMessageQueue,
)


@pytest.fixture
def teams_client():
    client = Mock()
    client.send_adaptive_card.return_value = {
        "success": True,
        "status_code": 200,
    }
    return client


@pytest.fixture
def queue():
    return TeamsMessageQueue()


@pytest.fixture
def service(teams_client, queue):
    return TeamsNotificationService(
        teams_client=teams_client,
        message_queue=queue,
        max_retries=3,
    )


@pytest.fixture
def alert():
    return Alert(
        alert_id="alert-001",
        sprint_id="101",
        board_id="10",
        alert_type=AlertType.BLOCKED_ISSUE,
        severity=AlertSeverity.HIGH,
        message="QA-102 is blocked",
        recommended_action="Investigate the blocker",
        issue_key="QA-102",
    )


@pytest.fixture
def sprint():
    return Sprint(
        id="101",
        name="Sprint 1",
        board_id="10",
        start_date=datetime.utcnow() - timedelta(days=7),
        end_date=datetime.utcnow() + timedelta(days=7),
        state=SprintState.ACTIVE,
        goal="Complete authentication module",
    )


@pytest.fixture
def health():
    return SprintHealth(
        sprint_id="101",
        board_id="10",
        health_score=75,
        completion_percentage=62.5,
        classification="Green",
        completion_probability=80,
    )


@pytest.fixture
def daily_summary():
    return DailySummary(
        sprint_id="101",
        board_id="10",
        sprint_name="Sprint 1",
        health_score=75,
        health_classification="Green",
        completion_percentage=62.5,
        completed_today=["QA-101"],
    )


@pytest.fixture
def retrospective():
    return Retrospective(
        sprint_id="101",
        board_id="10",
        sprint_name="Sprint 1",
        planned_story_points=40,
        delivered_story_points=35,
        completion_rate=87.5,
        velocity=35,
    )


def test_post_alert(service, teams_client, alert):
    result = service.post_alert(alert)

    assert result["success"] is True
    assert result["successful_count"] == 1
    assert result["queue_size"] == 0

    teams_client.send_adaptive_card.assert_called_once()


def test_post_alert_batch(service, teams_client, alert):
    result = service.post_alert_batch([alert, alert])

    assert result["success"] is True
    assert result["successful_count"] == 1
    teams_client.send_adaptive_card.assert_called_once()


def test_empty_alert_batch(service, teams_client):
    result = service.post_alert_batch([])

    assert result["success"] is False
    assert result["error"] == "No alerts to post"
    teams_client.send_adaptive_card.assert_not_called()


def test_post_sprint_health(
    service,
    teams_client,
    sprint,
    health,
):
    result = service.post_sprint_health(sprint, health)

    assert result["success"] is True
    teams_client.send_adaptive_card.assert_called_once()


def test_post_daily_standup(
    service,
    teams_client,
    daily_summary,
):
    result = service.post_daily_standup(daily_summary)

    assert result["success"] is True
    teams_client.send_adaptive_card.assert_called_once()


def test_post_retrospective(
    service,
    teams_client,
    retrospective,
):
    result = service.post_retrospective(retrospective)

    assert result["success"] is True
    teams_client.send_adaptive_card.assert_called_once()


def test_failed_delivery_retains_message(
    teams_client,
    queue,
    alert,
):
    teams_client.send_adaptive_card.side_effect = RuntimeError(
        "Simulated delivery failure"
    )

    service = TeamsNotificationService(
        teams_client=teams_client,
        message_queue=queue,
        max_retries=3,
    )

    result = service.post_alert(alert)

    assert result["success"] is False
    assert result["failed_count"] == 1
    assert result["queued_count"] == 1
    assert queue.size() == 1

    message = queue.get_all_messages()[0]
    assert message["retry_count"] == 1
    assert message["status"] == "queued"


def test_retry_limit_marks_message_failed(
    teams_client,
    queue,
    alert,
):
    teams_client.send_adaptive_card.side_effect = RuntimeError(
        "Simulated delivery failure"
    )

    service = TeamsNotificationService(
        teams_client=teams_client,
        message_queue=queue,
        max_retries=1,
    )

    result = service.post_alert(alert)

    assert result["success"] is False
    assert result["permanently_failed_count"] == 1

    message = queue.get_all_messages()[0]
    assert message["status"] == "failed"


def test_manual_retry_failed_message(
    teams_client,
    queue,
    alert,
):
    teams_client.send_adaptive_card.side_effect = RuntimeError(
        "Simulated delivery failure"
    )

    service = TeamsNotificationService(
        teams_client=teams_client,
        message_queue=queue,
        max_retries=1,
    )

    result = service.post_alert(alert)
    message_id = result["message_id"]

    assert service.retry_failed_message(message_id) is True

    message = queue.get_message(message_id)
    assert message["status"] == "queued"
    assert message["retry_count"] == 0


def test_queue_statistics(service, alert):
    service.message_queue.enqueue(
        payload={"type": "AdaptiveCard"},
        message_type="test",
        priority=5,
    )

    stats = service.get_queue_statistics()

    assert stats["total_messages"] == 1
    assert stats["queued_messages"] == 1
    assert stats["failed_messages"] == 0


def test_process_queue_delivers_pending_message(
    service,
    teams_client,
    alert,
):
    card = {
        "type": "AdaptiveCard",
        "version": "1.4",
        "body": [],
    }

    message_id = service.message_queue.enqueue(
        payload=card,
        message_type="test",
        priority=5,
    )

    result = service.process_queue()

    assert result["success"] is True
    assert result["attempted_count"] == 1
    assert result["successful_count"] == 1
    assert service.message_queue.get_message(message_id) is None
    teams_client.send_adaptive_card.assert_called_once()


def test_invalid_max_retries(teams_client):
    with pytest.raises(ValueError):
        TeamsNotificationService(
            teams_client=teams_client,
            max_retries=0,
        )
