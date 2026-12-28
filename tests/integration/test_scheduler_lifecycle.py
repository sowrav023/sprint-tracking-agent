import threading
import time

import pytest

from src.scheduler import Scheduler


def test_scheduler_executes_periodic_task():
    scheduler = Scheduler()
    execution_event = threading.Event()
    execution_count = {"count": 0}

    def task():
        execution_count["count"] += 1
        execution_event.set()

    scheduler.start()

    try:
        scheduler.schedule_periodic_task(
            task_id="integration_test",
            func=task,
            interval_minutes=1,
            start_immediately=True,
        )

        assert execution_event.wait(timeout=3)
        assert execution_count["count"] == 1

    finally:
        scheduler.stop()


def test_scheduler_stops_successfully():
    scheduler = Scheduler()

    scheduler.start()
    assert scheduler.is_running() is True

    scheduler.stop()

    assert scheduler.is_running() is False


def test_scheduler_can_restart_after_stop():
    scheduler = Scheduler()

    scheduler.start()
    scheduler.stop()

    scheduler.start()

    try:
        assert scheduler.is_running() is True
    finally:
        scheduler.stop()