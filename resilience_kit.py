"""resilience-kit: small, dependency-free building blocks for flaky systems."""
import functools
import random
import time

class RetryError(Exception):
    """Raised when all attempts are exhausted."""

    def __init__(self, attempts, last_exception):
        super().__init__(f"gave up after {attempts} attempts: {last_exception!r}")
        self.attempts = attempts
        self.last_exception = last_exception


def retry(attempts=3, base_delay=0.1, max_delay=5.0, jitter=True,
          exceptions=(Exception,), sleep=time.sleep, rng=random.random):
    """Retry a callable with exponential backoff and full jitter.

    `sleep` and `rng` are injectable so tests run instantly and deterministically.
    """
    if attempts < 1:
        raise ValueError("attempts must be >= 1")

    def decorator(fn):
        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            last = None
            for attempt in range(1, attempts + 1):
                try:
                    return fn(*args, **kwargs)
                except exceptions as exc:  # noqa: PERF203
                    last = exc
                    if attempt == attempts:
                        break
                    delay = min(max_delay, base_delay * (2 ** (attempt - 1)))
                    if jitter:
                        delay *= rng()
                    sleep(delay)
            raise RetryError(attempts, last)
        return wrapper
    return decorator


class CircuitOpenError(Exception):
    """Raised when a call is rejected because the circuit is open."""


class CircuitBreaker:
    """Classic three-state breaker: closed -> open -> half-open -> closed."""

    CLOSED, OPEN, HALF_OPEN = "closed", "open", "half_open"

    def __init__(self, failure_threshold=3, recovery_timeout=30.0, clock=time.monotonic):
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self._clock = clock
        self._failures = 0
        self._opened_at = None
        self.state = self.CLOSED

    def call(self, fn, *args, **kwargs):
        if self.state == self.OPEN:
            if self._clock() - self._opened_at >= self.recovery_timeout:
                self.state = self.HALF_OPEN
            else:
                raise CircuitOpenError("circuit is open")
        try:
            result = fn(*args, **kwargs)
        except Exception:
            self._record_failure()
            raise
        self._reset()
        return result

    def _record_failure(self):
        self._failures += 1
        if self.state == self.HALF_OPEN or self._failures >= self.failure_threshold:
            self.state = self.OPEN
            self._opened_at = self._clock()

    def _reset(self):
        self._failures = 0
        self.state = self.CLOSED
        self._opened_at = None


class TokenBucket:
    """Token-bucket rate limiter. `allow()` is non-blocking."""

    def __init__(self, rate, capacity, clock=time.monotonic):
        if rate <= 0 or capacity <= 0:
            raise ValueError("rate and capacity must be positive")
        self.rate = rate
        self.capacity = capacity
        self._clock = clock
        self._tokens = float(capacity)
        self._last = clock()

    def allow(self, cost=1):
        now = self._clock()
        self._tokens = min(self.capacity, self._tokens + (now - self._last) * self.rate)
        self._last = now
        if self._tokens >= cost:
            self._tokens -= cost
            return True
        return False
