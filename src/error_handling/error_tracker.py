"""Error tracking and monitoring for resilience."""

from collections import deque
from datetime import datetime, timedelta
from typing import Deque, Dict, List, Optional

from src.logger import get_logger

logger = get_logger(__name__)


class ErrorTracker:
    """Track and monitor errors across operations."""

    def __init__(self, window_minutes: int = 60, error_threshold: float = 0.10):
        """
        Initialize error tracker.

        Args:
            window_minutes: Time window for error rate calculation (default 60 minutes)
            error_threshold: Error rate threshold for alerts (default 10%)
        """
        self.window_minutes = window_minutes
        self.error_threshold = error_threshold
        self.errors: Deque[Dict] = deque()
        self.operations: Deque[Dict] = deque()
        self.error_counts: Dict[str, int] = {}
        self.operation_counts: Dict[str, int] = {}

        logger.info(
            "Initialized ErrorTracker",
            window_minutes=window_minutes,
            error_threshold=error_threshold,
        )

    def record_operation(
        self,
        operation_name: str,
        success: bool,
        error: Optional[str] = None,
        duration_ms: Optional[float] = None,
    ) -> None:
        """
        Record an operation result.

        Args:
            operation_name: Name of the operation
            success: Whether operation succeeded
            error: Error message if failed
            duration_ms: Operation duration in milliseconds
        """
        now = datetime.now()
        operation = {
            "name": operation_name,
            "success": success,
            "error": error,
            "duration_ms": duration_ms,
            "timestamp": now,
        }

        self.operations.append(operation)
        self.operation_counts[operation_name] = self.operation_counts.get(operation_name, 0) + 1

        if not success:
            self.errors.append(operation)
            self.error_counts[operation_name] = self.error_counts.get(operation_name, 0) + 1

            logger.error(
                "Operation failed",
                operation=operation_name,
                error=error,
                duration_ms=duration_ms,
            )
        else:
            logger.debug(
                "Operation succeeded",
                operation=operation_name,
                duration_ms=duration_ms,
            )

        # Clean up old entries
        self._cleanup_old_entries(now)

    def get_error_rate(self) -> float:
        """
        Get current error rate as percentage.

        Returns:
            Error rate (0.0 to 1.0)
        """
        if len(self.operations) == 0:
            return 0.0

        error_count = len(self.errors)
        total_count = len(self.operations)

        return error_count / total_count

    def get_error_rate_by_operation(self, operation_name: str) -> float:
        """
        Get error rate for specific operation.

        Args:
            operation_name: Name of the operation

        Returns:
            Error rate (0.0 to 1.0)
        """
        total = self.operation_counts.get(operation_name, 0)
        if total == 0:
            return 0.0

        errors = self.error_counts.get(operation_name, 0)
        return errors / total

    def is_error_rate_exceeded(self) -> bool:
        """
        Check if error rate exceeds threshold.

        Returns:
            True if error rate exceeds threshold
        """
        return self.get_error_rate() > self.error_threshold

    def get_recent_errors(self, limit: int = 10) -> List[Dict]:
        """
        Get recent errors.

        Args:
            limit: Maximum number of errors to return

        Returns:
            List of recent error dictionaries
        """
        return list(self.errors)[-limit:]

    def get_error_summary(self) -> Dict:
        """
        Get summary of errors and operations.

        Returns:
            Dictionary with error summary
        """
        total_operations = len(self.operations)
        total_errors = len(self.errors)
        error_rate = self.get_error_rate()

        return {
            "total_operations": total_operations,
            "total_errors": total_errors,
            "error_rate": error_rate,
            "error_rate_percentage": error_rate * 100,
            "threshold_exceeded": self.is_error_rate_exceeded(),
            "operations_by_name": dict(self.operation_counts),
            "errors_by_name": dict(self.error_counts),
        }

    def reset(self) -> None:
        """Reset all tracking data."""
        self.errors.clear()
        self.operations.clear()
        self.error_counts.clear()
        self.operation_counts.clear()

        logger.info("ErrorTracker reset")

    def _cleanup_old_entries(self, now: datetime) -> None:
        """
        Remove entries older than window.

        Args:
            now: Current datetime
        """
        cutoff_time = now - timedelta(minutes=self.window_minutes)

        # Remove old operations
        while self.operations and self.operations[0]["timestamp"] < cutoff_time:
            old_op = self.operations.popleft()
            op_name = old_op["name"]
            self.operation_counts[op_name] = max(0, self.operation_counts.get(op_name, 1) - 1)

        # Remove old errors
        while self.errors and self.errors[0]["timestamp"] < cutoff_time:
            old_err = self.errors.popleft()
            err_name = old_err["name"]
            self.error_counts[err_name] = max(0, self.error_counts.get(err_name, 1) - 1)
