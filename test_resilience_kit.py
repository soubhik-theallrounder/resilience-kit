import unittest
from resilience_kit import retry, RetryError, CircuitBreaker, CircuitOpenError, TokenBucket


class FakeClock:
    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t


class RetryTests(unittest.TestCase):
    def test_succeeds_after_failures(self):
        calls, sleeps = [], []

        @retry(attempts=3, base_delay=1, jitter=False, sleep=sleeps.append)
        def flaky():
            calls.append(1)
            if len(calls) < 3:
                raise ValueError("boom")
            return "ok"

        self.assertEqual(flaky(), "ok")
        self.assertEqual(sleeps, [1, 2])  # exponential backoff

    def test_gives_up(self):
        @retry(attempts=2, jitter=False, sleep=lambda s: None)
        def bad():
            raise KeyError("x")

        with self.assertRaises(RetryError) as ctx:
            bad()
        self.assertEqual(ctx.exception.attempts, 2)

    def test_only_listed_exceptions_retried(self):
        @retry(attempts=3, exceptions=(ValueError,), sleep=lambda s: None)
        def bad():
            raise TypeError("not retried")

        with self.assertRaises(TypeError):
            bad()


class BreakerTests(unittest.TestCase):
    def test_opens_then_recovers(self):
        clock = FakeClock()
        cb = CircuitBreaker(failure_threshold=2, recovery_timeout=10, clock=clock)

        def fail():
            raise RuntimeError

        for _ in range(2):
            with self.assertRaises(RuntimeError):
                cb.call(fail)
        self.assertEqual(cb.state, "open")
        with self.assertRaises(CircuitOpenError):
            cb.call(lambda: 1)
        clock.t = 11
        self.assertEqual(cb.call(lambda: 42), 42)
        self.assertEqual(cb.state, "closed")

    def test_half_open_failure_reopens(self):
        clock = FakeClock()
        cb = CircuitBreaker(failure_threshold=1, recovery_timeout=5, clock=clock)
        with self.assertRaises(RuntimeError):
            cb.call(lambda: (_ for _ in ()).throw(RuntimeError()))
        clock.t = 6
        with self.assertRaises(RuntimeError):
            cb.call(lambda: (_ for _ in ()).throw(RuntimeError()))
        self.assertEqual(cb.state, "open")


class BucketTests(unittest.TestCase):
    def test_refill(self):
        clock = FakeClock()
        tb = TokenBucket(rate=1, capacity=2, clock=clock)
        self.assertTrue(tb.allow())
        self.assertTrue(tb.allow())
        self.assertFalse(tb.allow())
        clock.t = 1.0
        self.assertTrue(tb.allow())


if __name__ == "__main__":
    unittest.main()
