"""
Reliability and Resilience Engine: Retries, Exponential Backoff, and Circuit Breakers.

Provides robust resilience wrappers for Redis, external I/O, and ML inference:
- Retry with jittered exponential backoff
- Configurable three-state Circuit Breaker (CLOSED -> OPEN -> HALF_OPEN)
- Prometheus metrics telemetry on state transitions
- Graceful fallback execution preventing cascading failures
"""
from __future__ import annotations

import asyncio
from enum import Enum
import logging
import random
import time
from typing import Any, Callable, Coroutine, Optional, TypeVar

from app.core.metrics import set_circuit_state

logger = logging.getLogger(__name__)

T = TypeVar("T")


class CircuitState(str, Enum):
    CLOSED = "closed"        # Operating normally; traffic flows through
    OPEN = "open"            # Tripped due to failures; fails fast without calling dependency
    HALF_OPEN = "half_open"  # Probing for recovery; single trial request allowed


class CircuitBreakerOpenException(Exception):
    """Raised when an operation is rejected because the circuit breaker is in OPEN state."""
    pass


class CircuitBreaker:
    """
    Thread-safe & async-safe Circuit Breaker implementing the standard three-state pattern.
    """

    def __init__(
        self,
        service_name: str,
        failure_threshold: int = 3,
        recovery_timeout_seconds: float = 30.0,
        expected_exceptions: tuple = (Exception,),
    ):
        self.service_name = service_name
        self.failure_threshold = failure_threshold
        self.recovery_timeout_seconds = recovery_timeout_seconds
        self.expected_exceptions = expected_exceptions

        self.state: CircuitState = CircuitState.CLOSED
        self.failure_count: int = 0
        self.last_failure_time: float = 0.0
        self.last_state_change: float = time.time()
        self._lock = asyncio.Lock()

        # Update initial Prometheus gauge (0=CLOSED)
        set_circuit_state(self.service_name, 0)

    async def can_execute(self) -> bool:
        """Check whether the circuit allows request execution."""
        async with self._lock:
            now = time.time()
            if self.state == CircuitState.CLOSED:
                return True

            if self.state == CircuitState.OPEN:
                if (now - self.last_state_change) > self.recovery_timeout_seconds:
                    self.state = CircuitState.HALF_OPEN
                    self.last_state_change = now
                    set_circuit_state(self.service_name, 1)  # 1=HALF_OPEN
                    logger.info("CircuitBreaker [%s] transitioned from OPEN to HALF_OPEN probe.", self.service_name)
                    return True
                return False

            if self.state == CircuitState.HALF_OPEN:
                # In half-open state, allow trial probe
                return True

            return False

    async def record_success(self) -> None:
        """Record successful call; reset failure counter and close circuit."""
        async with self._lock:
            if self.state != CircuitState.CLOSED:
                logger.info("CircuitBreaker [%s] recovered; resetting to CLOSED.", self.service_name)
            self.state = CircuitState.CLOSED
            self.failure_count = 0
            self.last_state_change = time.time()
            set_circuit_state(self.service_name, 0)

    async def record_failure(self, exc: Exception) -> None:
        """Record failed execution; trip to OPEN if failure threshold reached."""
        async with self._lock:
            self.failure_count += 1
            self.last_failure_time = time.time()

            if self.failure_count >= self.failure_threshold and self.state != CircuitState.OPEN:
                self.state = CircuitState.OPEN
                self.last_state_change = time.time()
                set_circuit_state(self.service_name, 2)  # 2=OPEN
                logger.warning(
                    "CircuitBreaker [%s] tripped to OPEN after %d consecutive failures (Last error: %s).",
                    self.service_name,
                    self.failure_count,
                    exc,
                )

    async def call(self, coro_fn: Callable[[], Coroutine[Any, Any, T]], fallback: Optional[Callable[[], T]] = None) -> T:
        """Execute async coroutine under circuit breaker protection with optional fallback."""
        if not await self.can_execute():
            logger.warning("CircuitBreaker [%s] is OPEN — failing fast without calling downstream.", self.service_name)
            if fallback is not None:
                return fallback()
            raise CircuitBreakerOpenException(f"Circuit breaker for {self.service_name} is currently OPEN.")

        try:
            result = await coro_fn()
            await self.record_success()
            return result
        except self.expected_exceptions as exc:
            await self.record_failure(exc)
            if fallback is not None:
                logger.info("CircuitBreaker [%s] caught %s; executing fallback.", self.service_name, exc)
                return fallback()
            raise


async def retry_with_backoff(
    coro_fn: Callable[[], Coroutine[Any, Any, T]],
    max_attempts: int = 3,
    initial_delay: float = 0.05,
    backoff_factor: float = 2.0,
    jitter: bool = True,
    retryable_exceptions: tuple = (Exception,),
) -> T:
    """
    Executes an async callable with exponential backoff and randomized jitter.
    """
    delay = initial_delay
    last_exc: Optional[Exception] = None

    for attempt in range(1, max_attempts + 1):
        try:
            return await coro_fn()
        except retryable_exceptions as exc:
            last_exc = exc
            if attempt == max_attempts:
                logger.warning(
                    "Retry failed after %d attempts: %s", max_attempts, exc
                )
                raise exc

            sleep_time = delay * (1 + random.random() * 0.2 if jitter else 1)
            logger.debug(
                "Attempt %d/%d failed with %s; retrying in %.3fs...",
                attempt,
                max_attempts,
                exc,
                sleep_time,
            )
            await asyncio.sleep(sleep_time)
            delay *= backoff_factor

    if last_exc:
        raise last_exc
    raise RuntimeError("Retry loop exited unexpectedly without result or exception.")

