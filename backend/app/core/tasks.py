"""
Background task management with exponential backoff and circuit breaker.
Handles async processing of document extractions.
"""
import asyncio
import time
from functools import wraps
from typing import Callable, Optional, Any
from datetime import datetime, timedelta
import logging

logger = logging.getLogger(__name__)


class CircuitBreaker:
    """Prevents cascading failures to external APIs (Gemini)."""

    def __init__(self, failure_threshold: int = 5, recovery_timeout: int = 60):
        self.failure_count = 0
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.last_failure_time: Optional[datetime] = None
        self.state = "CLOSED"  # CLOSED, OPEN, HALF_OPEN

    def record_success(self):
        """Reset on success."""
        self.failure_count = 0
        self.last_failure_time = None
        self.state = "CLOSED"

    def record_failure(self):
        """Increment failure count."""
        self.failure_count += 1
        self.last_failure_time = datetime.now()

        if self.failure_count >= self.failure_threshold:
            self.state = "OPEN"
            logger.warning(
                f"Circuit breaker opened after {self.failure_count} failures"
            )

    def can_execute(self) -> bool:
        """Check if request can proceed."""
        if self.state == "CLOSED":
            return True

        if self.state == "OPEN":
            if self.last_failure_time and \
               datetime.now() - self.last_failure_time > timedelta(seconds=self.recovery_timeout):
                self.state = "HALF_OPEN"
                logger.info("Circuit breaker entering HALF_OPEN state")
                return True
            return False

        # HALF_OPEN - allow single request to test recovery
        return True

    def get_status(self) -> dict:
        return {
            "state": self.state,
            "failure_count": self.failure_count,
            "last_failure": self.last_failure_time.isoformat() if self.last_failure_time else None,
        }


class ExponentialBackoffRetry:
    """Retry with exponential backoff for transient failures."""

    def __init__(
        self,
        max_retries: int = 3,
        initial_delay_seconds: float = 1.0,
        max_delay_seconds: float = 60.0,
        backoff_multiplier: float = 2.0,
        jitter: bool = True,
    ):
        self.max_retries = max_retries
        self.initial_delay = initial_delay_seconds
        self.max_delay = max_delay_seconds
        self.backoff_multiplier = backoff_multiplier
        self.jitter = jitter

    def get_delay(self, retry_count: int) -> float:
        """Calculate delay for nth retry."""
        delay = min(
            self.initial_delay * (self.backoff_multiplier ** retry_count),
            self.max_delay
        )

        if self.jitter:
            import random
            delay *= random.uniform(0.8, 1.2)

        return delay

    async def execute_with_retry(
        self,
        func: Callable,
        *args,
        transient_errors: tuple = (Exception,),
        **kwargs
    ) -> Any:
        """Execute async function with retries."""
        last_exception = None

        for attempt in range(self.max_retries + 1):
            try:
                return await func(*args, **kwargs)
            except transient_errors as e:
                last_exception = e

                if attempt < self.max_retries:
                    delay = self.get_delay(attempt)
                    logger.warning(
                        f"Attempt {attempt + 1}/{self.max_retries + 1} failed. "
                        f"Retrying in {delay:.2f}s. Error: {str(e)[:100]}"
                    )
                    await asyncio.sleep(delay)
                else:
                    logger.error(
                        f"All {self.max_retries + 1} attempts failed. "
                        f"Final error: {str(e)}"
                    )

        raise last_exception


# Global circuit breaker for Gemini API
gemini_circuit_breaker = CircuitBreaker(failure_threshold=5, recovery_timeout=60)

# Retry policy for transient errors
extraction_retry = ExponentialBackoffRetry(
    max_retries=3,
    initial_delay_seconds=1.0,
    max_delay_seconds=30.0,
)


def with_circuit_breaker(circuit_breaker: CircuitBreaker):
    """Decorator to wrap API calls with circuit breaker."""
    def decorator(func: Callable):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            if not circuit_breaker.can_execute():
                raise Exception(
                    f"Circuit breaker is {circuit_breaker.state}. "
                    "Service temporarily unavailable."
                )

            try:
                result = await func(*args, **kwargs)
                circuit_breaker.record_success()
                return result
            except Exception as e:
                circuit_breaker.record_failure()
                raise

        return wrapper
    return decorator


async def execute_with_timeout(
    coro,
    timeout_seconds: float,
    operation_name: str = "Operation"
):
    """Execute coroutine with timeout."""
    try:
        return await asyncio.wait_for(coro, timeout=timeout_seconds)
    except asyncio.TimeoutError:
        logger.error(f"{operation_name} timed out after {timeout_seconds}s")
        raise TimeoutError(f"{operation_name} exceeded {timeout_seconds}s timeout")
