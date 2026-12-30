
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

def test_analyze_sprint_comments_collects_findings(app):
    from types import SimpleNamespace

    application, jira, *_ = app

    sprint = SimpleNamespace(
        issues=[
            SimpleNamespace(key="PROJ-1"),
            SimpleNamespace(key="PROJ-2"),
        ]
    )

    jira.fetch_issue_comments.side_effect = [
        [{"body": "This issue is blocked by an external dependency"}],
        [{"body": "Please investigate the performance issue"}],
    ]

    result = application._analyze_sprint_comments(sprint)

    assert len(result["findings"]) > 0
    assert result["retrieval_errors"] == []
    jira.fetch_issue_comments.assert_any_call("PROJ-1")
    jira.fetch_issue_comments.assert_any_call("PROJ-2")


def test_analyze_sprint_comments_continues_after_jira_failure(app):
    from types import SimpleNamespace

    application, jira, *_ = app

    sprint = SimpleNamespace(
        issues=[
            SimpleNamespace(key="PROJ-1"),
            SimpleNamespace(key="PROJ-2"),
        ]
    )

    jira.fetch_issue_comments.side_effect = [
        RuntimeError("Jira API unavailable"),
        [{"body": "This issue is blocked"}],
    ]

    result = application._analyze_sprint_comments(sprint)

    assert len(result["retrieval_errors"]) == 1
    assert result["retrieval_errors"][0]["issue_key"] == "PROJ-1"
    assert len(result["findings"]) > 0


def make_email_test_summary():
    from types import SimpleNamespace

    return SimpleNamespace(
        sprint_id="SPRINT-EMAIL-1",
        board_id="BOARD-1",
        sprint_name="Sprint Email Test",
        generated_at="2026-12-29",
        health_score=85,
        health_classification="Healthy",
        completion_percentage=75.0,
        completion_probability=90.0,
        spillover_risk="Low",
        completed_today=["PROJ-1"],
        in_progress=["PROJ-2"],
        blockers=["PROJ-3"],
        stale_issues=[],
        top_risks=["External dependency"],
        at_risk_issues=["PROJ-3"],
        recommended_focus=["Resolve PROJ-3 blocker"],
        overloaded_engineers=[],
        comment_findings=[
            {
                "category": "blocker",
                "issue_key": "PROJ-3",
                "comment": "Blocked by external dependency",
                "author": "Developer",
            }
        ],
        metrics={"total_issues": 4},
        jira_board_url="https://example.atlassian.net",
    )


def test_process_sprint_caches_report_without_sending_email(app):
    from types import SimpleNamespace

    application, jira, state, health_calc, blocker, alert_engine, teams = app

    sprint = SimpleNamespace(id="SPRINT-EMAIL-1", board_id="BOARD-1")
    health = SimpleNamespace(health_score=85, completion_probability=90.0)

    email_service = Mock()
    report_generator = Mock()
    report_generator.generate_daily_standup.return_value = (
        make_email_test_summary()
    )

    application.email_notification_service = email_service
    application.report_generator = report_generator
    application.teams_notification_service = None

    jira.fetch_active_sprint.return_value = sprint
    health_calc.calculate_health.return_value = health
    blocker.detect_blockers.return_value = []
    alert_engine.generate_alerts.return_value = []

    result = application.process_board("BOARD-1")

    assert result["success"] is True
    assert result["email_result"] is None
    assert application.latest_summaries["BOARD-1"] is not None

    email_service.send_email.assert_not_called()
    state.save_sprint_state.assert_called_once()
    teams.post_alert_batch.assert_not_called()
    teams.process_queue.assert_not_called()


def test_send_daily_email_reports_sends_cached_summary(app):
    application, *_ = app

    email_service = Mock()
    email_service.send_email.return_value = {"success": True}

    application.email_notification_service = email_service
    application.latest_summaries = {
        "BOARD-1": make_email_test_summary()
    }

    results = application.send_daily_email_reports()

    assert results["BOARD-1"]["success"] is True
    email_service.send_email.assert_called_once()

    email_args = email_service.send_email.call_args.kwargs
    assert "Sprint Email Test" in email_args["subject"]
    assert "85/100" in email_args["text_body"]
    assert "PROJ-3" in email_args["text_body"]
    assert "Blocked by external dependency" in email_args["text_body"]


def test_daily_email_failure_does_not_stop_other_board_reports(app):
    application, *_ = app

    email_service = Mock()
    email_service.send_email.side_effect = [
        {"success": True},
        RuntimeError("SMTP unavailable"),
    ]

    summary = make_email_test_summary()
    application.email_notification_service = email_service
    application.latest_summaries = {
        "BOARD-1": summary,
        "BOARD-2": summary,
    }

    results = application.send_daily_email_reports()

    assert results["BOARD-1"]["success"] is True
    assert results["BOARD-2"]["success"] is False
    assert results["BOARD-2"]["error"] == "RuntimeError"
    assert email_service.send_email.call_count == 2


def test_daily_email_without_service_returns_empty_results(app):
    application, *_ = app

    application.email_notification_service = None
    application.latest_summaries = {
        "BOARD-1": make_email_test_summary()
    }

    results = application.send_daily_email_reports()

    assert results == {}


def test_daily_email_without_cached_summaries_returns_empty(app):
    application, *_ = app

    application.email_notification_service = Mock()
    application.latest_summaries = {}

    results = application.send_daily_email_reports()

    assert results == {}
    application.email_notification_service.send_email.assert_not_called()

def test_start_polling_schedules_daily_email(app):
    application, *_ = app

    application.email_notification_service = Mock()
    application.standup_time = "09:00"
    application.standup_timezone = "Asia/Kolkata"

    scheduler = Mock()
    scheduler.is_running.return_value = False
    application.scheduler = scheduler

    application.start_polling(
        ["BOARD-1"],
        interval_minutes=60,
        start_immediately=False,
    )

    scheduler.schedule_daily_task.assert_called_once_with(
        task_id="daily_sprint_email",
        func=application.send_daily_email_reports,
        hour=9,
        minute=0,
        timezone="Asia/Kolkata",
    )
def test_process_board_clears_cached_summary_without_active_sprint(app):
    application, jira, *_ = app

    application.latest_summaries["BOARD-1"] = Mock()
    jira.fetch_active_sprint.return_value = None

    result = application.process_board("BOARD-1")

    assert result["status"] == "no_active_sprint"
    assert "BOARD-1" not in application.latest_summaries


def test_process_board_clears_cached_summary_after_fetch_failure(app):
    application, jira, *_ = app

    application.latest_summaries["BOARD-1"] = Mock()
    jira.fetch_active_sprint.side_effect = RuntimeError("Jira unavailable")

    result = application.process_board("BOARD-1")

    assert result["success"] is False
    assert "BOARD-1" not in application.latest_summaries


def test_process_all_boards_clears_failed_board_summary(app):
    application, jira, *_ = app

    application.latest_summaries["BOARD-1"] = Mock()
    jira.fetch_all_boards.return_value = {"BOARD-1": None}

    result = application.process_all_boards(["BOARD-1"])

    assert result["BOARD-1"]["success"] is True
    assert "BOARD-1" not in application.latest_summaries
@pytest.mark.parametrize(
    "standup_time",
    ["25:00", "09:60", "9:00", "invalid"],
)
def test_start_polling_rejects_invalid_standup_time(app, standup_time):
    application, *_ = app

    application.email_notification_service = Mock()
    application.standup_time = standup_time

    scheduler = Mock()
    scheduler.is_running.return_value = False
    application.scheduler = scheduler

    with pytest.raises(ValueError, match="standup_time"):
        application.start_polling(["BOARD-1"])

    scheduler.schedule_periodic_task.assert_not_called()