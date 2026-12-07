# resilience-kit

A small Python helper for the times when the thing you are calling (an API, an LLM endpoint, a queue) fails or is slow. No dependencies.

What is in it:

- `retry`: tries again after a failure, waiting a bit longer each time, with some randomness so many callers don't all retry together.
- `CircuitBreaker`: stops calling a service that keeps failing, then tries it again after a cool-off period.
- `TokenBucket`: keeps you under a calls-per-second limit without blocking.

Sleep, clock and random are passed in, so the tests run instantly and give the same result every time.

```python
from resilience_kit import retry, CircuitBreaker

@retry(attempts=4, base_delay=0.2)
def call_model():
    ...

breaker = CircuitBreaker(failure_threshold=3, recovery_timeout=30)
breaker.call(call_model)
```

## Run the tests
```
python -m unittest discover
```

## Notes
Written with AI assistance and reviewed by the author. MIT licensed.
