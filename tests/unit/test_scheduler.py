"""Unit tests for Scheduler."""

import time
from datetime import datetime, timedelta
from unittest.mock import MagicMock, Mock, patch

import pytest

from src.scheduler import Scheduler


class TestSchedulerInitialization:
    """Test Scheduler initialization."""

    def test_init(self) -> None:
        """Test scheduler initialization."""
        scheduler = Scheduler()
        assert scheduler.scheduler is not None
        assert len(scheduler.jobs) == 0
        assert len(scheduler.event_handlers) == 0

    def test_is_running_initially_false(self) -> None:
        """Test that scheduler is not running initially."""
        scheduler = Scheduler()
        assert scheduler.is_running() is False


class TestSchedulerStartStop:
    """Test Scheduler start and stop."""

    def test_start(self) -> None:
        """Test starting the scheduler."""
        scheduler = Scheduler()
        scheduler.start()
        assert scheduler.is_running() is True
        scheduler.stop()

    def test_stop(self) -> None:
        """Test stopping the scheduler."""
        scheduler = Scheduler()
        scheduler.start()
        scheduler.stop()
        assert scheduler.is_running() is False

    def test_start_already_running(self) -> None:
        """Test starting scheduler that is already running."""
        scheduler = Scheduler()
        scheduler.start()
        try:
            with pytest.raises(RuntimeError, match="already running"):
                scheduler.start()
        finally:
            scheduler.stop()

    def test_stop_not_running(self) -> None:
        """Test stopping scheduler that is not running."""
        scheduler = Scheduler()
        with pytest.raises(RuntimeError, match="not running"):
            scheduler.stop()


class TestSchedulerPeriodicTasks:
    """Test periodic task scheduling."""

    def test_schedule_periodic_task(self) -> None:
        """Test scheduling a periodic task."""
        scheduler = Scheduler()
        scheduler.start()
        try:
            mock_func = MagicMock()
            scheduler.schedule_periodic_task("test_task", mock_func, 60)

            assert "test_task" in scheduler.jobs
            assert scheduler.jobs["test_task"]["interval_minutes"] == 60
        finally:
            scheduler.stop()

    def test_schedule_periodic_task_duplicate(self) -> None:
        """Test scheduling duplicate task raises error."""
        scheduler = Scheduler()
        scheduler.start()
        try:
            mock_func = MagicMock()
            scheduler.schedule_periodic_task("test_task", mock_func, 60)

            with pytest.raises(ValueError, match="already scheduled"):
                scheduler.schedule_periodic_task("test_task", mock_func, 60)
        finally:
            scheduler.stop()

    def test_schedule_periodic_task_invalid_interval(self) -> None:
        """Test scheduling with invalid interval."""
        scheduler = Scheduler()
        scheduler.start()
        try:
            mock_func = MagicMock()

            with pytest.raises(ValueError, match="must be positive"):
                scheduler.schedule_periodic_task("test_task", mock_func, 0)

            with pytest.raises(ValueError, match="must be positive"):
                scheduler.schedule_periodic_task("test_task", mock_func, -1)
        finally:
            scheduler.stop()

    def test_schedule_periodic_task_start_immediately(self) -> None:
        """Test scheduling periodic task with immediate execution."""
        scheduler = Scheduler()
        scheduler.start()
        try:
            mock_func = MagicMock()
            scheduler.schedule_periodic_task(
                "test_task",
                mock_func,
                60,
                start_immediately=True,
            )

            # Function should be called immediately
            mock_func.assert_called_once()
            assert scheduler.jobs["test_task"]["last_run"] is not None
        finally:
            scheduler.stop()

    def test_schedule_periodic_task_start_immediately_error(self) -> None:
        """Test immediate execution error is logged."""
        scheduler = Scheduler()
        scheduler.start()
        try:
            mock_func = MagicMock(side_effect=Exception("Test error"))
            scheduler.schedule_periodic_task(
                "test_task",
                mock_func,
                60,
                start_immediately=True,
            )

            # Task should still be scheduled despite error
            assert "test_task" in scheduler.jobs
            assert scheduler.jobs["test_task"]["last_run"] is None
        finally:
            scheduler.stop()


class TestSchedulerDailyTasks:
    """Test daily task scheduling."""

    def test_schedule_daily_task(self):
        scheduler = Scheduler()
        scheduler.start()
        try:
            scheduler.schedule_daily_task("daily_task", MagicMock(), 9, 0)
            assert scheduler.jobs["daily_task"]["hour"] == 9
            assert scheduler.jobs["daily_task"]["minute"] == 0
        finally:
            scheduler.stop()

    def test_schedule_daily_task_duplicate(self):
        scheduler = Scheduler()
        scheduler.start()
        try:
            func = MagicMock()
            scheduler.schedule_daily_task("daily_task", func, 9, 0)
            with pytest.raises(ValueError, match="already scheduled"):
                scheduler.schedule_daily_task("daily_task", func, 10, 0)
        finally:
            scheduler.stop()

    def test_schedule_daily_task_invalid_hour(self):
        scheduler = Scheduler()
        scheduler.start()
        try:
            with pytest.raises(ValueError, match="hour must be between"):
                scheduler.schedule_daily_task("task", MagicMock(), 24, 0)
        finally:
            scheduler.stop()

    def test_schedule_daily_task_invalid_minute(self):
        scheduler = Scheduler()
        scheduler.start()
        try:
            with pytest.raises(ValueError, match="minute must be between"):
                scheduler.schedule_daily_task("task", MagicMock(), 9, 60)
        finally:
            scheduler.stop()

    def test_schedule_daily_task_valid_boundaries(self):
        scheduler = Scheduler()
        scheduler.start()
        try:
            scheduler.schedule_daily_task("midnight", MagicMock(), 0, 0)
            scheduler.schedule_daily_task("last_minute", MagicMock(), 23, 59)
            assert "midnight" in scheduler.jobs
            assert "last_minute" in scheduler.jobs
        finally:
            scheduler.stop()

    def test_schedule_daily_task_with_timezone(self):
        scheduler = Scheduler()
        scheduler.start()
        try:
            scheduler.schedule_daily_task(
                "india_task", MagicMock(), 9, 0, timezone="Asia/Kolkata"
            )
            assert scheduler.jobs["india_task"]["timezone"] == "Asia/Kolkata"
        finally:
            scheduler.stop()

    def test_schedule_daily_task_invalid_timezone(self):
        scheduler = Scheduler()
        scheduler.start()
        try:
            with pytest.raises(ValueError, match="Invalid timezone"):
                scheduler.schedule_daily_task(
                    "invalid_task", MagicMock(), 9, 0,
                    timezone="Invalid/Timezone",
                )
        finally:
            scheduler.stop()

    def test_schedule_daily_task_without_timezone(self):
        scheduler = Scheduler()
        scheduler.start()
        try:
            scheduler.schedule_daily_task("default_task", MagicMock(), 9, 0)
            assert (
                scheduler.jobs["default_task"]["timezone"]
                == "scheduler_default"
            )
        finally:
            scheduler.stop()


class TestSchedulerUnschedule:
    """Test unscheduling tasks."""

    def test_unschedule_task(self) -> None:
        """Test unscheduling a task."""
        scheduler = Scheduler()
        scheduler.start()
        try:
            mock_func = MagicMock()
            scheduler.schedule_periodic_task("test_task", mock_func, 60)

            assert "test_task" in scheduler.jobs
            scheduler.unschedule_task("test_task")
            assert "test_task" not in scheduler.jobs
        finally:
            scheduler.stop()

    def test_unschedule_nonexistent_task(self) -> None:
        """Test unscheduling nonexistent task raises error."""
        scheduler = Scheduler()
        scheduler.start()
        try:
            with pytest.raises(ValueError, match="not found"):
                scheduler.unschedule_task("nonexistent")
        finally:
            scheduler.stop()


class TestSchedulerEventHandlers:
    """Test event handler registration and triggering."""

    def test_register_event_handler(self) -> None:
        """Test registering an event handler."""
        scheduler = Scheduler()
        mock_handler = MagicMock()

        scheduler.register_event_handler("blocker_detected", mock_handler)

        assert "blocker_detected" in scheduler.event_handlers
        assert mock_handler in scheduler.event_handlers["blocker_detected"]

    def test_register_event_handler_invalid(self) -> None:
        """Test registering non-callable handler raises error."""
        scheduler = Scheduler()

        with pytest.raises(ValueError, match="must be callable"):
            scheduler.register_event_handler("event", "not_callable")

    def test_register_multiple_handlers_same_event(self) -> None:
        """Test registering multiple handlers for same event."""
        scheduler = Scheduler()
        handler1 = MagicMock()
        handler2 = MagicMock()

        scheduler.register_event_handler("event", handler1)
        scheduler.register_event_handler("event", handler2)

        assert len(scheduler.event_handlers["event"]) == 2
        assert handler1 in scheduler.event_handlers["event"]
        assert handler2 in scheduler.event_handlers["event"]

    def test_unregister_event_handler(self) -> None:
        """Test unregistering an event handler."""
        scheduler = Scheduler()
        mock_handler = MagicMock()

        scheduler.register_event_handler("event", mock_handler)
        scheduler.unregister_event_handler("event", mock_handler)

        assert mock_handler not in scheduler.event_handlers.get("event", [])

    def test_unregister_nonexistent_event(self) -> None:
        """Test unregistering handler for nonexistent event."""
        scheduler = Scheduler()
        mock_handler = MagicMock()

        with pytest.raises(ValueError, match="not found"):
            scheduler.unregister_event_handler("nonexistent", mock_handler)

    def test_unregister_nonexistent_handler(self) -> None:
        """Test unregistering nonexistent handler."""
        scheduler = Scheduler()
        handler1 = MagicMock()
        handler2 = MagicMock()

        scheduler.register_event_handler("event", handler1)

        with pytest.raises(ValueError, match="not found"):
            scheduler.unregister_event_handler("event", handler2)

    def test_trigger_event(self) -> None:
        """Test triggering an event."""
        scheduler = Scheduler()
        mock_handler = MagicMock()

        scheduler.register_event_handler("blocker_detected", mock_handler)
        scheduler.trigger_event("blocker_detected", issue_key="PROJ-123")

        mock_handler.assert_called_once_with(issue_key="PROJ-123")

    def test_trigger_event_multiple_handlers(self) -> None:
        """Test triggering event with multiple handlers."""
        scheduler = Scheduler()
        handler1 = MagicMock()
        handler2 = MagicMock()

        scheduler.register_event_handler("event", handler1)
        scheduler.register_event_handler("event", handler2)
        scheduler.trigger_event("event", data="test")

        handler1.assert_called_once_with(data="test")
        handler2.assert_called_once_with(data="test")

    def test_trigger_event_no_handlers(self) -> None:
        """Test triggering event with no handlers."""
        scheduler = Scheduler()
        # Should not raise error
        scheduler.trigger_event("nonexistent_event")

    def test_trigger_event_handler_error(self) -> None:
        """Test that handler error doesn't stop other handlers."""
        scheduler = Scheduler()
        handler1 = MagicMock(side_effect=Exception("Handler error"))
        handler2 = MagicMock()

        scheduler.register_event_handler("event", handler1)
        scheduler.register_event_handler("event", handler2)
        scheduler.trigger_event("event")

        # Both handlers should be called despite first one raising error
        handler1.assert_called_once()
        handler2.assert_called_once()


class TestSchedulerJobStatus:
    """Test job status retrieval."""

    def test_get_job_status(self) -> None:
        """Test getting job status."""
        scheduler = Scheduler()
        scheduler.start()
        try:
            mock_func = MagicMock()
            scheduler.schedule_periodic_task("test_task", mock_func, 60)

            status = scheduler.get_job_status("test_task")

            assert status["interval_minutes"] == 60
            assert status["created_at"] is not None
            assert status["is_running"] is True
        finally:
            scheduler.stop()

    def test_get_job_status_nonexistent(self) -> None:
        """Test getting status of nonexistent job."""
        scheduler = Scheduler()

        with pytest.raises(ValueError, match="not found"):
            scheduler.get_job_status("nonexistent")

    def test_get_all_jobs(self) -> None:
        """Test getting all jobs."""
        scheduler = Scheduler()
        scheduler.start()
        try:
            mock_func = MagicMock()
            scheduler.schedule_periodic_task("task1", mock_func, 60)
            scheduler.schedule_periodic_task("task2", mock_func, 120)

            jobs = scheduler.get_all_jobs()

            assert len(jobs) == 2
            task_ids = [job["task_id"] for job in jobs]
            assert "task1" in task_ids
            assert "task2" in task_ids
        finally:
            scheduler.stop()

    def test_get_all_jobs_empty(self) -> None:
        """Test getting all jobs when none scheduled."""
        scheduler = Scheduler()

        jobs = scheduler.get_all_jobs()

        assert len(jobs) == 0


class TestSchedulerIntegration:
    """Integration tests for Scheduler."""

    def test_schedule_and_unschedule_multiple_tasks(self) -> None:
        """Test scheduling and unscheduling multiple tasks."""
        scheduler = Scheduler()
        scheduler.start()
        try:
            mock_func = MagicMock()

            # Schedule multiple tasks
            scheduler.schedule_periodic_task("task1", mock_func, 60)
            scheduler.schedule_periodic_task("task2", mock_func, 120)
            scheduler.schedule_daily_task("task3", mock_func, 9, 0)

            assert len(scheduler.jobs) == 3

            # Unschedule one task
            scheduler.unschedule_task("task2")

            assert len(scheduler.jobs) == 2
            assert "task2" not in scheduler.jobs
        finally:
            scheduler.stop()

    def test_event_handlers_with_multiple_events(self) -> None:
        """Test multiple event types with handlers."""
        scheduler = Scheduler()

        handler1 = MagicMock()
        handler2 = MagicMock()
        handler3 = MagicMock()

        scheduler.register_event_handler("blocker_detected", handler1)
        scheduler.register_event_handler("health_changed", handler2)
        scheduler.register_event_handler("health_changed", handler3)

        scheduler.trigger_event("blocker_detected", issue="PROJ-1")
        scheduler.trigger_event("health_changed", health="Critical")

        handler1.assert_called_once_with(issue="PROJ-1")
        handler2.assert_called_once_with(health="Critical")
        handler3.assert_called_once_with(health="Critical")

    def test_scheduler_lifecycle(self) -> None:
        """Test complete scheduler lifecycle."""
        scheduler = Scheduler()

        # Initially not running
        assert scheduler.is_running() is False

        # Start scheduler
        scheduler.start()
        assert scheduler.is_running() is True

        # Schedule tasks
        mock_func = MagicMock()
        scheduler.schedule_periodic_task("task1", mock_func, 60)
        assert len(scheduler.jobs) == 1

        # Register event handlers
        handler = MagicMock()
        scheduler.register_event_handler("event", handler)
        assert len(scheduler.event_handlers) == 1

        # Trigger event
        scheduler.trigger_event("event")
        handler.assert_called_once()

        # Stop scheduler
        scheduler.stop()
        assert scheduler.is_running() is False


class TestSchedulerEdgeCases:
    """Test edge cases for Scheduler."""

    def test_schedule_task_with_none_function(self) -> None:
        """Test scheduling with None function."""
        scheduler = Scheduler()
        scheduler.start()
        try:
            # APScheduler will handle this, but we should test behavior
            with pytest.raises(Exception):
                scheduler.schedule_periodic_task("task", None, 60)
        finally:
            scheduler.stop()

    def test_trigger_event_with_kwargs(self) -> None:
        """Test triggering event with various kwargs."""
        scheduler = Scheduler()
        handler = MagicMock()

        scheduler.register_event_handler("event", handler)
        scheduler.trigger_event(
            "event",
            issue_key="PROJ-123",
            severity="High",
            timestamp=datetime.now(),
        )

        # Verify all kwargs were passed
        call_kwargs = handler.call_args[1]
        assert call_kwargs["issue_key"] == "PROJ-123"
        assert call_kwargs["severity"] == "High"
        assert isinstance(call_kwargs["timestamp"], datetime)

    def test_get_job_status_after_unschedule(self) -> None:
        """Test getting status of unscheduled job."""
        scheduler = Scheduler()
        scheduler.start()
        try:
            mock_func = MagicMock()
            scheduler.schedule_periodic_task("task", mock_func, 60)
            scheduler.unschedule_task("task")

            with pytest.raises(ValueError, match="not found"):
                scheduler.get_job_status("task")
        finally:
            scheduler.stop()

    def test_schedule_many_tasks(self) -> None:
        """Test scheduling many tasks."""
        scheduler = Scheduler()
        scheduler.start()
        try:
            mock_func = MagicMock()

            # Schedule 100 tasks
            for i in range(100):
                scheduler.schedule_periodic_task(f"task_{i}", mock_func, 60)

            assert len(scheduler.jobs) == 100

            # Get all jobs
            jobs = scheduler.get_all_jobs()
            assert len(jobs) == 100
        finally:
            scheduler.stop()
