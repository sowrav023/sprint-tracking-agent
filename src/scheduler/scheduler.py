"""Scheduler for periodic tasks and event-driven triggers."""

from datetime import datetime, timedelta
from typing import Callable, Dict, List, Optional

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from src.logger import get_logger

logger = get_logger(__name__)


class Scheduler:
    """Scheduler for periodic tasks and event-driven triggers."""

    def __init__(self):
        """Initialize the scheduler."""
        self.scheduler = BackgroundScheduler()
        self.jobs: Dict[str, Dict] = {}
        self.event_handlers: Dict[str, List[Callable]] = {}
        logger.info("Initialized Scheduler")

    def start(self) -> None:
        """
        Start the scheduler.

        Raises:
            RuntimeError: If scheduler is already running
        """
        if self.scheduler.running:
            raise RuntimeError("Scheduler is already running")

        self.scheduler.start()
        logger.info("Scheduler started")

    def stop(self) -> None:
        """
        Stop the scheduler.

        Raises:
            RuntimeError: If scheduler is not running
        """
        if not self.scheduler.running:
            raise RuntimeError("Scheduler is not running")

        self.scheduler.shutdown()
        logger.info("Scheduler stopped")

    def schedule_periodic_task(
        self,
        task_id: str,
        func: Callable,
        interval_minutes: int,
        start_immediately: bool = False,
    ) -> None:
        """
        Schedule a periodic task to run at regular intervals.

        Args:
            task_id: Unique identifier for the task
            func: Callable to execute
            interval_minutes: Interval in minutes between executions
            start_immediately: Whether to run immediately on first schedule

        Raises:
            ValueError: If task_id already exists or interval is invalid
        """
        if task_id in self.jobs:
            raise ValueError(f"Task {task_id} already scheduled")

        if interval_minutes <= 0:
            raise ValueError("interval_minutes must be positive")

        try:
            job = self.scheduler.add_job(
                func,
                trigger=IntervalTrigger(minutes=interval_minutes),
                id=task_id,
                name=task_id,
                replace_existing=False,
            )

            self.jobs[task_id] = {
                "job_id": job.id,
                "func": func,
                "interval_minutes": interval_minutes,
                "created_at": datetime.now(),
                "last_run": None,
               "next_run": getattr(job, "next_run_time", None),
            }

            logger.info(
                "Scheduled periodic task",
                task_id=task_id,
                interval_minutes=interval_minutes,
            )

            if start_immediately:
                try:
                    func()
                    self.jobs[task_id]["last_run"] = datetime.now()
                    logger.info("Executed task immediately", task_id=task_id)
                except Exception as e:
                    logger.error(
                        "Error executing task immediately",
                        task_id=task_id,
                        error=str(e),
                    )

        except Exception as e:
            logger.error(
                "Failed to schedule periodic task",
                task_id=task_id,
                error=str(e),
            )
            raise

    def schedule_daily_task(
        self,
        task_id: str,
        func: Callable,
        hour: int,
        minute: int = 0,
        timezone: Optional[str] = None,
    ) -> None:
        """Schedule a task to run daily at a specific time and timezone."""

        if task_id in self.jobs:
            raise ValueError(f"Task {task_id} already scheduled")

        if not (0 <= hour <= 23):
            raise ValueError("hour must be between 0 and 23")

        if not (0 <= minute <= 59):
            raise ValueError("minute must be between 0 and 59")

        tz = None
        if timezone:
            try:
                tz = ZoneInfo(timezone)
            except (ZoneInfoNotFoundError, ValueError) as e:
                raise ValueError(f"Invalid timezone: {timezone}") from e

        try:
            job = self.scheduler.add_job(
                func,
                trigger=CronTrigger(
                    hour=hour,
                    minute=minute,
                    timezone=tz,
                ),
                id=task_id,
                name=task_id,
                replace_existing=False,
            )

            self.jobs[task_id] = {
                "job_id": job.id,
                "func": func,
                "hour": hour,
                "minute": minute,
                "timezone": timezone or "scheduler_default",
                "created_at": datetime.now(),
                "last_run": None,
                "next_run": getattr(job, "next_run_time", None),
            }

            logger.info(
                "Scheduled daily task",
                task_id=task_id,
                hour=hour,
                minute=minute,
                timezone=timezone or "scheduler_default",
            )

        except Exception as e:
            logger.error(
                "Failed to schedule daily task",
                task_id=task_id,
                error=str(e),
            )
            raise

    def unschedule_task(self, task_id: str) -> None:
        """
        Unschedule a task.

        Args:
            task_id: Unique identifier for the task

        Raises:
            ValueError: If task_id does not exist
        """
        if task_id not in self.jobs:
            raise ValueError(f"Task {task_id} not found")

        try:
            job_id = self.jobs[task_id]["job_id"]
            self.scheduler.remove_job(job_id)
            del self.jobs[task_id]

            logger.info("Unscheduled task", task_id=task_id)

        except Exception as e:
            logger.error(
                "Failed to unschedule task",
                task_id=task_id,
                error=str(e),
            )
            raise

    def register_event_handler(
        self,
        event_type: str,
        handler: Callable,
    ) -> None:
        """
        Register an event handler for a specific event type.

        Args:
            event_type: Type of event (e.g., "blocker_detected", "health_changed")
            handler: Callable to execute when event occurs

        Raises:
            ValueError: If handler is not callable
        """
        if not callable(handler):
            raise ValueError("handler must be callable")

        if event_type not in self.event_handlers:
            self.event_handlers[event_type] = []

        self.event_handlers[event_type].append(handler)

        logger.info(
            "Registered event handler",
            event_type=event_type,
            handler_count=len(self.event_handlers[event_type]),
        )

    def unregister_event_handler(
        self,
        event_type: str,
        handler: Callable,
    ) -> None:
        """
        Unregister an event handler.

        Args:
            event_type: Type of event
            handler: Callable to remove

        Raises:
            ValueError: If event_type or handler not found
        """
        if event_type not in self.event_handlers:
            raise ValueError(f"Event type {event_type} not found")

        if handler not in self.event_handlers[event_type]:
            raise ValueError(f"Handler not found for event type {event_type}")

        self.event_handlers[event_type].remove(handler)

        logger.info(
            "Unregistered event handler",
            event_type=event_type,
            handler_count=len(self.event_handlers[event_type]),
        )

    def trigger_event(
        self,
        event_type: str,
        **kwargs,
    ) -> None:
        """
        Trigger an event and execute all registered handlers.

        Args:
            event_type: Type of event to trigger
            **kwargs: Additional arguments to pass to handlers
        """
        if event_type not in self.event_handlers:
            logger.debug("No handlers registered for event", event_type=event_type)
            return

        handlers = self.event_handlers[event_type]
        logger.info(
            "Triggering event",
            event_type=event_type,
            handler_count=len(handlers),
        )

        for handler in handlers:
            try:
                handler(**kwargs)
            except Exception as e:
                handler_name = getattr(handler, "__name__", str(handler))
                logger.error(
                    "Error executing event handler",
                    event_type=event_type,
                    handler=handler_name,
                    error=str(e),
                )

    def get_job_status(self, task_id: str) -> Dict:
        """
        Get the status of a scheduled task.

        Args:
            task_id: Unique identifier for the task

        Returns:
            Dictionary with job status information

        Raises:
            ValueError: If task_id does not exist
        """
        if task_id not in self.jobs:
            raise ValueError(f"Task {task_id} not found")

        job_info = self.jobs[task_id].copy()
        job_info["is_running"] = self.scheduler.running

        return job_info

    def get_all_jobs(self) -> List[Dict]:
        """
        Get status of all scheduled jobs.

        Returns:
            List of job status dictionaries
        """
        jobs_list = []
        for task_id, job_info in self.jobs.items():
            info = job_info.copy()
            info["task_id"] = task_id
            jobs_list.append(info)

        return jobs_list

    def is_running(self) -> bool:
        """
        Check if scheduler is running.

        Returns:
            True if scheduler is running, False otherwise
        """
        return self.scheduler.running
