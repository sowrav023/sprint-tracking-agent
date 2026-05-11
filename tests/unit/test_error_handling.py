"""Unit tests for error handling and resilience."""

import time
from datetime import datetime, timedelta
from unittest.mock import MagicMock, Mock, patch

import pytest

from src.error_handling import ErrorTracker, ResilienceHandler


class TestErrorTrackerInitialization:
    """Test ErrorTracker initialization."""

    def test_init_default(self) -> None:
        """Test initialization with defaults."""
        tracker = ErrorTracker()
        assert tracker.window_minutes == 60
        assert tracker.error_threshold == 0.10
        assert len(tracker.errors) == 0
        assert len(tracker.operations) == 0

    def test_init_custom(self) -> None:
        """Test initialization with custom values."""
        tracker = ErrorTracker(window_minutes=30, error_threshold=0.05)
        assert tracker.window_minutes == 30
        assert tracker.error_threshold == 0.05


class TestErrorTrackerRecordOperation:
    """Test recording operations."""

    def test_record_successful_operation(self) -> None:
        """Test recording successful operation."""
        tracker = ErrorTracker()
        tracker.record_operation("fetch_data", success=True, duration_ms=100)

        assert len(tracker.operations) == 1
        assert len(tracker.errors) == 0
        assert tracker.operation_counts["fetch_data"] == 1
        assert tracker.error_counts.get("fetch_data", 0) == 0

    def test_record_failed_operation(self) -> None:
        """Test recording failed operation."""
        tracker = ErrorTracker()
        tracker.record_operation(
            "fetch_data",
            success=False,
            error="Connection timeout",
            duration_ms=5000,
        )

        assert len(tracker.operations) == 1
        assert len(tracker.errors) == 1
        assert tracker.operation_counts["fetch_data"] == 1
        assert tracker.error_counts["fetch_data"] == 1

    def test_record_multiple_operations(self) -> None:
        """Test recording multiple operations."""
        tracker = ErrorTracker()

        tracker.record_operation("op1", success=True)
        tracker.record_operation("op2", success=False, error="Error 1")
        tracker.record_operation("op1", success=False, error="Error 2")
        tracker.record_operation("op2", success=True)

        assert len(tracker.operations) == 4
        assert len(tracker.errors) == 2
        assert tracker.operation_counts["op1"] == 2
        assert tracker.operation_counts["op2"] == 2
        assert tracker.error_counts["op1"] == 1
        assert tracker.error_counts["op2"] == 1

    def test_record_operation_with_duration(self) -> None:
        """Test recording operation with duration."""
        tracker = ErrorTracker()
        tracker.record_operation("fetch_data", success=True, duration_ms=250.5)

        operation = list(tracker.operations)[0]
        assert operation["duration_ms"] == 250.5


class TestErrorTrackerErrorRate:
    """Test error rate calculation."""

    def test_error_rate_no_operations(self) -> None:
        """Test error rate with no operations."""
        tracker = ErrorTracker()
        assert tracker.get_error_rate() == 0.0

    def test_error_rate_all_success(self) -> None:
        """Test error rate with all successful operations."""
        tracker = ErrorTracker()
        for i in range(10):
            tracker.record_operation(f"op{i}", success=True)

        assert tracker.get_error_rate() == 0.0

    def test_error_rate_all_failed(self) -> None:
        """Test error rate with all failed operations."""
        tracker = ErrorTracker()
        for i in range(10):
            tracker.record_operation(f"op{i}", success=False, error="Error")

        assert tracker.get_error_rate() == 1.0

    def test_error_rate_mixed(self) -> None:
        """Test error rate with mixed operations."""
        tracker = ErrorTracker()
        for i in range(7):
            tracker.record_operation(f"op{i}", success=True)
        for i in range(3):
            tracker.record_operation(f"op{i}", success=False, error="Error")

        assert tracker.get_error_rate() == 0.3

    def test_error_rate_by_operation(self) -> None:
        """Test error rate for specific operation."""
        tracker = ErrorTracker()

        tracker.record_operation("fetch", success=True)
        tracker.record_operation("fetch", success=True)
        tracker.record_operation("fetch", success=False, error="Error")

        assert tracker.get_error_rate_by_operation("fetch") == pytest.approx(1/3)
        assert tracker.get_error_rate_by_operation("nonexistent") == 0.0

    def test_error_rate_exceeded(self) -> None:
        """Test error rate threshold checking."""
        tracker = ErrorTracker(error_threshold=0.20)

        # 10% error rate - should not exceed (1/10 = 0.10)
        for i in range(9):
            tracker.record_operation(f"op{i}", success=True)
        tracker.record_operation("op9", success=False, error="Error")

        assert tracker.is_error_rate_exceeded() is False

        # 33% error rate - should exceed (2/6 = 0.33)
        tracker.record_operation("op10", success=False, error="Error")
        tracker.record_operation("op11", success=False, error="Error")
        tracker.record_operation("op12", success=False, error="Error")

        assert tracker.is_error_rate_exceeded() is True


class TestErrorTrackerRecentErrors:
    """Test retrieving recent errors."""

    def test_get_recent_errors_empty(self) -> None:
        """Test getting recent errors when none exist."""
        tracker = ErrorTracker()
        errors = tracker.get_recent_errors()

        assert len(errors) == 0

    def test_get_recent_errors(self) -> None:
        """Test getting recent errors."""
        tracker = ErrorTracker()

        for i in range(5):
            tracker.record_operation(f"op{i}", success=False, error=f"Error {i}")

        errors = tracker.get_recent_errors(limit=3)

        assert len(errors) == 3
        assert errors[0]["error"] == "Error 2"
        assert errors[1]["error"] == "Error 3"
        assert errors[2]["error"] == "Error 4"

    def test_get_recent_errors_limit(self) -> None:
        """Test recent errors limit."""
        tracker = ErrorTracker()

        for i in range(20):
            tracker.record_operation(f"op{i}", success=False, error=f"Error {i}")

        errors = tracker.get_recent_errors(limit=5)

        assert len(errors) == 5


class TestErrorTrackerSummary:
    """Test error summary."""

    def test_get_error_summary(self) -> None:
        """Test getting error summary."""
        tracker = ErrorTracker()

        for i in range(7):
            tracker.record_operation("fetch", success=True)
        for i in range(3):
            tracker.record_operation("fetch", success=False, error="Error")

        summary = tracker.get_error_summary()

        assert summary["total_operations"] == 10
        assert summary["total_errors"] == 3
        assert summary["error_rate"] == 0.3
        assert summary["error_rate_percentage"] == 30.0
        assert summary["threshold_exceeded"] is True  # Default threshold is 0.10, so 0.30 exceeds it
        assert summary["operations_by_name"]["fetch"] == 10
        assert summary["errors_by_name"]["fetch"] == 3


class TestErrorTrackerReset:
    """Test resetting tracker."""

    def test_reset(self) -> None:
        """Test resetting tracker."""
        tracker = ErrorTracker()

        tracker.record_operation("op1", success=True)
        tracker.record_operation("op2", success=False, error="Error")

        assert len(tracker.operations) == 2
        assert len(tracker.errors) == 1

        tracker.reset()

        assert len(tracker.operations) == 0
        assert len(tracker.errors) == 0
        assert len(tracker.operation_counts) == 0
        assert len(tracker.error_counts) == 0


class TestResilienceHandlerInitialization:
    """Test ResilienceHandler initialization."""

    def test_init(self) -> None:
        """Test initialization."""
        handler = ResilienceHandler()
        assert len(handler.component_status) == 0
        assert len(handler.component_errors) == 0
        assert len(handler.fallback_handlers) == 0


class TestResilienceHandlerComponentRegistration:
    """Test component registration."""

    def test_register_component(self) -> None:
        """Test registering a component."""
        handler = ResilienceHandler()
        handler.register_component("data_collection")

        assert "data_collection" in handler.component_status
        assert handler.component_status["data_collection"] is True
        assert handler.component_errors["data_collection"] == []

    def test_register_multiple_components(self) -> None:
        """Test registering multiple components."""
        handler = ResilienceHandler()

        handler.register_component("data_collection")
        handler.register_component("analysis")
        handler.register_component("reporting")

        assert len(handler.component_status) == 3
        assert all(handler.component_status.values())


class TestResilienceHandlerFallback:
    """Test fallback handler registration."""

    def test_register_fallback_handler(self) -> None:
        """Test registering fallback handler."""
        handler = ResilienceHandler()
        fallback_func = MagicMock(return_value="fallback_result")

        handler.register_fallback_handler("data_collection", fallback_func)

        assert "data_collection" in handler.fallback_handlers
        assert handler.fallback_handlers["data_collection"] == fallback_func

    def test_register_fallback_handler_invalid(self) -> None:
        """Test registering non-callable fallback."""
        handler = ResilienceHandler()

        with pytest.raises(ValueError, match="must be callable"):
            handler.register_fallback_handler("data_collection", "not_callable")


class TestResilienceHandlerExecuteWithFallback:
    """Test executing with fallback."""

    def test_execute_success(self) -> None:
        """Test successful execution."""
        handler = ResilienceHandler()
        handler.register_component("data_collection")

        mock_func = MagicMock(return_value="success_result")
        result = handler.execute_with_fallback("data_collection", mock_func)

        assert result == "success_result"
        assert handler.is_component_healthy("data_collection") is True

    def test_execute_failure_no_fallback(self) -> None:
        """Test execution failure without fallback."""
        handler = ResilienceHandler()
        handler.register_component("data_collection")

        mock_func = MagicMock(side_effect=Exception("Operation failed"))

        with pytest.raises(Exception, match="Operation failed"):
            handler.execute_with_fallback("data_collection", mock_func)

        assert handler.is_component_healthy("data_collection") is False

    def test_execute_failure_with_fallback(self) -> None:
        """Test execution failure with fallback."""
        handler = ResilienceHandler()
        handler.register_component("data_collection")

        mock_func = MagicMock(side_effect=Exception("Operation failed"))
        fallback_func = MagicMock(return_value="fallback_result")

        handler.register_fallback_handler("data_collection", fallback_func)

        result = handler.execute_with_fallback("data_collection", mock_func)

        assert result == "fallback_result"
        assert handler.is_component_healthy("data_collection") is False

    def test_execute_with_args_kwargs(self) -> None:
        """Test execution with arguments."""
        handler = ResilienceHandler()
        handler.register_component("data_collection")

        mock_func = MagicMock(return_value="result")
        result = handler.execute_with_fallback(
            "data_collection",
            mock_func,
            "arg1",
            "arg2",
            key1="value1",
            key2="value2",
        )

        assert result == "result"
        mock_func.assert_called_once_with("arg1", "arg2", key1="value1", key2="value2")

    def test_execute_fallback_failure(self) -> None:
        """Test fallback failure."""
        handler = ResilienceHandler()
        handler.register_component("data_collection")

        mock_func = MagicMock(side_effect=Exception("Operation failed"))
        fallback_func = MagicMock(side_effect=Exception("Fallback failed"))

        handler.register_fallback_handler("data_collection", fallback_func)

        with pytest.raises(Exception, match="Fallback failed"):
            handler.execute_with_fallback("data_collection", mock_func)


class TestResilienceHandlerComponentStatus:
    """Test component status tracking."""

    def test_is_component_healthy(self) -> None:
        """Test checking component health."""
        handler = ResilienceHandler()
        handler.register_component("data_collection")

        assert handler.is_component_healthy("data_collection") is True

    def test_get_component_status(self) -> None:
        """Test getting component status."""
        handler = ResilienceHandler()
        handler.register_component("data_collection")

        mock_func = MagicMock(side_effect=Exception("Error 1"))
        fallback_func = MagicMock(return_value="fallback")
        handler.register_fallback_handler("data_collection", fallback_func)

        handler.execute_with_fallback("data_collection", mock_func)

        status = handler.get_component_status("data_collection")

        assert status["component"] == "data_collection"
        assert status["healthy"] is False
        assert len(status["errors"]) == 1
        assert status["error_count"] == 1

    def test_get_all_component_status(self) -> None:
        """Test getting all component status."""
        handler = ResilienceHandler()

        handler.register_component("data_collection")
        handler.register_component("analysis")
        handler.register_component("reporting")

        statuses = handler.get_all_component_status()

        assert len(statuses) == 3
        assert all(s["healthy"] for s in statuses)

    def test_reset_component(self) -> None:
        """Test resetting component status."""
        handler = ResilienceHandler()
        handler.register_component("data_collection")

        mock_func = MagicMock(side_effect=Exception("Error"))
        fallback_func = MagicMock(return_value="fallback")
        handler.register_fallback_handler("data_collection", fallback_func)

        handler.execute_with_fallback("data_collection", mock_func)

        assert handler.is_component_healthy("data_collection") is False

        handler.reset_component("data_collection")

        assert handler.is_component_healthy("data_collection") is True
        assert len(handler.component_errors["data_collection"]) == 0


class TestResilienceHandlerErrorTracking:
    """Test error tracking in resilience handler."""

    def test_error_tracking_limit(self) -> None:
        """Test that only last 10 errors are kept."""
        handler = ResilienceHandler()
        handler.register_component("data_collection")

        mock_func = MagicMock(side_effect=Exception("Error"))

        for i in range(15):
            try:
                handler.execute_with_fallback("data_collection", mock_func)
            except Exception:
                pass

        errors = handler.component_errors["data_collection"]
        assert len(errors) == 10

    def test_multiple_component_errors(self) -> None:
        """Test error tracking for multiple components."""
        handler = ResilienceHandler()

        handler.register_component("data_collection")
        handler.register_component("analysis")

        mock_func1 = MagicMock(side_effect=Exception("Error 1"))
        mock_func2 = MagicMock(side_effect=Exception("Error 2"))

        try:
            handler.execute_with_fallback("data_collection", mock_func1)
        except Exception:
            pass

        try:
            handler.execute_with_fallback("analysis", mock_func2)
        except Exception:
            pass

        assert len(handler.component_errors["data_collection"]) == 1
        assert len(handler.component_errors["analysis"]) == 1


class TestErrorHandlingIntegration:
    """Integration tests for error handling."""

    def test_error_tracker_and_resilience_handler(self) -> None:
        """Test using error tracker with resilience handler."""
        tracker = ErrorTracker()
        handler = ResilienceHandler()

        handler.register_component("data_collection")

        mock_func = MagicMock(return_value="result")

        # Successful operations
        for i in range(7):
            result = handler.execute_with_fallback("data_collection", mock_func)
            tracker.record_operation("data_collection", success=True)

        # Failed operations
        mock_func.side_effect = Exception("Error")
        for i in range(3):
            try:
                handler.execute_with_fallback("data_collection", mock_func)
            except Exception:
                tracker.record_operation("data_collection", success=False, error="Error")

        assert tracker.get_error_rate() == 0.3
        assert handler.is_component_healthy("data_collection") is False

    def test_graceful_degradation_scenario(self) -> None:
        """Test graceful degradation scenario."""
        handler = ResilienceHandler()

        # Register components
        handler.register_component("data_collection")
        handler.register_component("analysis")
        handler.register_component("reporting")

        # Register fallback for data collection
        fallback_data = MagicMock(return_value={"cached": True})
        handler.register_fallback_handler("data_collection", fallback_data)

        # Simulate data collection failure
        mock_fetch = MagicMock(side_effect=Exception("API error"))
        result = handler.execute_with_fallback("data_collection", mock_fetch)

        assert result == {"cached": True}
        assert handler.is_component_healthy("data_collection") is False
        assert handler.is_component_healthy("analysis") is True
        assert handler.is_component_healthy("reporting") is True


class TestErrorHandlingEdgeCases:
    """Test edge cases for error handling."""

    def test_error_tracker_cleanup(self) -> None:
        """Test that old entries are cleaned up."""
        tracker = ErrorTracker(window_minutes=1)

        # Record operation
        tracker.record_operation("op1", success=True)
        assert len(tracker.operations) == 1

        # Simulate time passing
        with patch("src.error_handling.error_tracker.datetime") as mock_datetime:
            mock_datetime.now.return_value = datetime.now() + timedelta(minutes=2)
            tracker.record_operation("op2", success=True)

        # Old operation should be cleaned up
        assert len(tracker.operations) == 1

    def test_resilience_handler_unregistered_component(self) -> None:
        """Test executing with unregistered component."""
        handler = ResilienceHandler()

        mock_func = MagicMock(return_value="result")
        result = handler.execute_with_fallback("unregistered", mock_func)

        assert result == "result"
        assert "unregistered" in handler.component_status

    def test_error_rate_precision(self) -> None:
        """Test error rate calculation precision."""
        tracker = ErrorTracker()

        # Record 1000 operations with 333 failures
        for i in range(667):
            tracker.record_operation(f"op{i}", success=True)
        for i in range(333):
            tracker.record_operation(f"op{i}", success=False, error="Error")

        error_rate = tracker.get_error_rate()
        assert error_rate == pytest.approx(0.333, rel=0.01)
