"""Resilience handler for graceful degradation and error recovery."""

import traceback
from typing import Any, Callable, Dict, List, Optional

from src.logger import get_logger

logger = get_logger(__name__)


class ResilienceHandler:
    """Handle errors with graceful degradation and recovery."""

    def __init__(self):
        """Initialize resilience handler."""
        self.component_status: Dict[str, bool] = {}
        self.component_errors: Dict[str, List[str]] = {}
        self.fallback_handlers: Dict[str, Callable] = {}

        logger.info("Initialized ResilienceHandler")

    def register_component(self, component_name: str) -> None:
        """
        Register a component for monitoring.

        Args:
            component_name: Name of the component
        """
        self.component_status[component_name] = True
        self.component_errors[component_name] = []

        logger.info("Registered component", component=component_name)

    def register_fallback_handler(
        self,
        component_name: str,
        handler: Callable,
    ) -> None:
        """
        Register a fallback handler for a component.

        Args:
            component_name: Name of the component
            handler: Callable to execute as fallback

        Raises:
            ValueError: If handler is not callable
        """
        if not callable(handler):
            raise ValueError("handler must be callable")

        self.fallback_handlers[component_name] = handler

        logger.info(
            "Registered fallback handler",
            component=component_name,
        )

    def execute_with_fallback(
        self,
        component_name: str,
        func: Callable,
        *args,
        **kwargs,
    ) -> Any:
        """
        Execute function with fallback on error.

        Args:
            component_name: Name of the component
            func: Function to execute
            *args: Positional arguments for function
            **kwargs: Keyword arguments for function

        Returns:
            Result from function or fallback handler
        """
        try:
            result = func(*args, **kwargs)
            self._mark_component_healthy(component_name)
            return result

        except Exception as e:
            self._mark_component_unhealthy(component_name, str(e))

            # Log error with full context
            logger.error(
                "Component operation failed",
                component=component_name,
                error=str(e),
                traceback=traceback.format_exc(),
            )

            # Try fallback handler if available
            if component_name in self.fallback_handlers:
                try:
                    logger.info(
                        "Executing fallback handler",
                        component=component_name,
                    )
                    fallback_handler = self.fallback_handlers[component_name]
                    return fallback_handler(*args, **kwargs)

                except Exception as fallback_error:
                    logger.error(
                        "Fallback handler failed",
                        component=component_name,
                        error=str(fallback_error),
                    )
                    raise

            # Re-raise if no fallback
            raise

    def is_component_healthy(self, component_name: str) -> bool:
        """
        Check if component is healthy.

        Args:
            component_name: Name of the component

        Returns:
            True if component is healthy
        """
        return self.component_status.get(component_name, True)

    def get_component_status(self, component_name: str) -> Dict:
        """
        Get status of a component.

        Args:
            component_name: Name of the component

        Returns:
            Dictionary with component status
        """
        return {
            "component": component_name,
            "healthy": self.is_component_healthy(component_name),
            "errors": self.component_errors.get(component_name, []),
            "error_count": len(self.component_errors.get(component_name, [])),
        }

    def get_all_component_status(self) -> List[Dict]:
        """
        Get status of all components.

        Returns:
            List of component status dictionaries
        """
        return [
            self.get_component_status(component)
            for component in self.component_status.keys()
        ]

    def reset_component(self, component_name: str) -> None:
        """
        Reset component status.

        Args:
            component_name: Name of the component
        """
        self.component_status[component_name] = True
        self.component_errors[component_name] = []

        logger.info("Reset component status", component=component_name)

    def _mark_component_healthy(self, component_name: str) -> None:
        """
        Mark component as healthy.

        Args:
            component_name: Name of the component
        """
        if component_name not in self.component_status:
            self.register_component(component_name)

        if not self.component_status[component_name]:
            logger.info("Component recovered", component=component_name)

        self.component_status[component_name] = True

    def _mark_component_unhealthy(self, component_name: str, error: str) -> None:
        """
        Mark component as unhealthy.

        Args:
            component_name: Name of the component
            error: Error message
        """
        if component_name not in self.component_status:
            self.register_component(component_name)

        self.component_status[component_name] = False

        if component_name not in self.component_errors:
            self.component_errors[component_name] = []

        self.component_errors[component_name].append(error)

        # Keep only last 10 errors
        if len(self.component_errors[component_name]) > 10:
            self.component_errors[component_name] = self.component_errors[component_name][-10:]

        logger.warning(
            "Component marked unhealthy",
            component=component_name,
            error=error,
        )
