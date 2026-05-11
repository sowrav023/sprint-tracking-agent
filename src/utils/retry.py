import time
from functools import wraps
from typing import Any, Callable, Optional, Tuple, Type


def retry_with_backoff(
    func: Optional[Callable] = None,
    *,
    max_retries: int = 3,
    initial_delay: float = 1.0,
    backoff_factor: float = 2.0,
    exceptions: Tuple[Type[Exception], ...] = (Exception,),
) -> Any:
    """
    Retry a function with exponential backoff.

    Supports both usages:

    1. Direct call:
        retry_with_backoff(my_func, max_retries=3)

    2. Decorator:
        @retry_with_backoff(max_retries=3)
        def my_func(): ...
    """

    def decorator(inner_func: Callable) -> Callable:
        @wraps(inner_func)
        def wrapper(*args, **kwargs):
            delay = initial_delay
            last_exception = None

            for attempt in range(max_retries + 1):
                try:
                    return inner_func(*args, **kwargs)
                except exceptions as exc:
                    last_exception = exc
                    if attempt >= max_retries:
                        raise
                    time.sleep(delay)
                    delay *= backoff_factor

            raise last_exception

        return wrapper

    # Direct-call mode: execute immediately
    if func is not None and callable(func):
        return decorator(func)()

    # Decorator mode
    return decorator


class RetryDecorator:
    def __init__(
        self,
        max_retries: int = 3,
        initial_delay: float = 1.0,
        backoff_factor: float = 2.0,
        exceptions: Tuple[Type[Exception], ...] = (Exception,),
    ):
        self.max_retries = max_retries
        self.initial_delay = initial_delay
        self.backoff_factor = backoff_factor
        self.exceptions = exceptions

    def __call__(self, func: Callable) -> Callable:
        return retry_with_backoff(
            func,
            max_retries=self.max_retries,
            initial_delay=self.initial_delay,
            backoff_factor=self.backoff_factor,
            exceptions=self.exceptions,
        )