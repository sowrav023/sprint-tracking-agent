
from unittest.mock import Mock

import pytest

from src.application import SprintTrackingApplication
from src.scheduler import Scheduler

@pytest.fixture
def app():
    jira = Mock()
    state = Mock()
    health = Mock()
    blocker = Mock()
    alerts = Mock()
    teams = Mock()

    application = SprintTrackingApplication(
        jira_client=jira,
        state_manager=state,
        health_calculator=health,
        blocker_detector=blocker,
        alert_engine=alerts,
        teams_notification_service=teams,
    )

    return application, jira, state, health, blocker, alerts, teams


def test_process_board_without_active_sprint(app):
    application, jira, *_ = app

    jira.fetch_active_sprint.return_value = None

    result = application.process_board("BOARD-1")

    assert result["success"] is True
    assert result["status"] == "no_active_sprint"


def test_process_board_fetch_failure(app):
    application, jira, *_ = app

    jira.fetch_active_sprint.side_effect = RuntimeError("Jira unavailable")

    result = application.process_board("BOARD-1")

    assert result["success"] is False
    assert "Jira unavailable" in result["error"]


def test_process_all_boards_empty_input(app):
    application, jira, *_ = app

    result = application.process_all_boards([])

    assert result == {}
    jira.fetch_all_boards.assert_not_called()


def test_process_all_boards_fetch_failure(app):
    application, jira, *_ = app

    jira.fetch_all_boards.side_effect = RuntimeError("API failure")

    result = application.process_all_boards(["BOARD-1", "BOARD-2"])

    assert result["BOARD-1"]["success"] is False
    assert result["BOARD-2"]["success"] is False


def test_start_polling_without_scheduler(app):
    application, *_ = app

    with pytest.raises(RuntimeError, match="No scheduler configured"):
        application.start_polling(["BOARD-1"])


def test_start_polling_requires_board_ids(app):
    application, *_ = app
    application.scheduler = Mock()

    with pytest.raises(ValueError, match="At least one board ID"):
        application.start_polling([])

def test_process_board_success_with_alerts(app):
    from types import SimpleNamespace

    application, jira, state, health_calc, blocker, alert_engine, teams = app

    sprint = SimpleNamespace(id="SPRINT-1", board_id="BOARD-1")
    health = SimpleNamespace(
        health_score=85,
        completion_probability=90.0,
    )
    detected_alert = Mock()

    jira.fetch_active_sprint.return_value = sprint
    health_calc.calculate_health.return_value = health
    blocker.detect_blockers.return_value = [{"issue_key": "TEST-1"}]
    alert_engine.generate_alerts.return_value = [detected_alert]
    teams.post_alert_batch.return_value = {"success": True}

    result = application.process_board("BOARD-1")

    assert result["success"] is True
    assert result["sprint_id"] == "SPRINT-1"
    assert result["health"] == health
    assert len(result["blockers"]) == 1
    assert len(result["alerts"]) == 1

    health_calc.calculate_health.assert_called_once_with(sprint)
    blocker.detect_blockers.assert_called_once_with(sprint)
    state.save_sprint_state.assert_called_once()
    state.save_alert.assert_called_once_with(detected_alert)
    teams.post_alert_batch.assert_called_once_with([detected_alert])


def test_process_board_success_without_alerts(app):
    from types import SimpleNamespace

    application, jira, state, health_calc, blocker, alert_engine, teams = app

    sprint = SimpleNamespace(id="SPRINT-2", board_id="BOARD-1")
    health = SimpleNamespace(
        health_score=90,
        completion_probability=95.0,
    )

    jira.fetch_active_sprint.return_value = sprint
    health_calc.calculate_health.return_value = health
    blocker.detect_blockers.return_value = []
    alert_engine.generate_alerts.return_value = []
    teams.process_queue.return_value = {"processed": 0}

    result = application.process_board("BOARD-1")

    assert result["success"] is True
    assert result["alerts"] == []

    state.save_sprint_state.assert_called_once()
    state.save_alert.assert_not_called()
    teams.process_queue.assert_called_once_with()
    teams.post_alert_batch.assert_not_called()


def test_process_all_boards_processes_successful_sprint(app):
    from types import SimpleNamespace

    application, jira, state, health_calc, blocker, alert_engine, teams = app

    sprint = SimpleNamespace(id="SPRINT-3", board_id="BOARD-1")
    health = SimpleNamespace(
        health_score=80,
        completion_probability=85.0,
    )

    jira.fetch_all_boards.return_value = {
        "BOARD-1": sprint,
        "BOARD-2": None,
    }
    health_calc.calculate_health.return_value = health
    blocker.detect_blockers.return_value = []
    alert_engine.generate_alerts.return_value = []

    result = application.process_all_boards(["BOARD-1", "BOARD-2"])

    assert result["BOARD-1"]["success"] is True
    assert result["BOARD-2"]["status"] == "no_active_sprint_or_fetch_failed"
    assert result["BOARD-1"]["sprint_id"] == "SPRINT-3"


def test_process_board_handles_analysis_failure(app):
    from types import SimpleNamespace

    application, jira, state, health_calc, blocker, alert_engine, teams = app

    sprint = SimpleNamespace(id="SPRINT-4", board_id="BOARD-1")

    jira.fetch_active_sprint.return_value = sprint
    health_calc.calculate_health.side_effect = RuntimeError("Calculation failed")

    result = application.process_board("BOARD-1")

    assert result["success"] is False
    assert "Calculation failed" in result["error"]

    state.save_sprint_state.assert_not_called()
    teams.post_alert_batch.assert_not_called()
def test_start_polling_starts_scheduler(app):
    application, jira, *_ = app
    scheduler = Mock()
    scheduler.is_running.return_value = False
    application.scheduler = scheduler

    application.start_polling(
        ["BOARD-1"],
        interval_minutes=15,
        start_immediately=False,
    )

    scheduler.schedule_periodic_task.assert_called_once()
    scheduler.start.assert_called_once()

    kwargs = scheduler.schedule_periodic_task.call_args.kwargs
    assert kwargs["task_id"] == "sprint_tracking_cycle"
    assert kwargs["interval_minutes"] == 15
    assert kwargs["start_immediately"] is False


def test_start_polling_does_not_start_running_scheduler(app):
    application, *_ = app
    scheduler = Mock()
    scheduler.is_running.return_value = True
    application.scheduler = scheduler

    application.start_polling(
        ["BOARD-1"],
        start_immediately=False,
    )

    scheduler.schedule_periodic_task.assert_called_once()
    scheduler.start.assert_not_called()


def test_stop_polling_stops_running_scheduler(app):
    application, *_ = app
    scheduler = Mock()
    scheduler.is_running.return_value = True
    application.scheduler = scheduler

    application.stop_polling()

    scheduler.stop.assert_called_once()


def test_stop_polling_when_scheduler_is_not_running(app):
    application, *_ = app
    scheduler = Mock()
    scheduler.is_running.return_value = False
    application.scheduler = scheduler

    application.stop_polling()

    scheduler.stop.assert_not_called()


def test_start_polling_rejects_invalid_interval(app):
    application, *_ = app
    scheduler = Scheduler()
    application.scheduler = scheduler

    with pytest.raises(ValueError):
        application.start_polling(
            ["BOARD-1"],
            interval_minutes=0,
            start_immediately=False,
        )

    assert not scheduler.is_running()