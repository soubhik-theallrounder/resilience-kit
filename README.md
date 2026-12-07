# resilience-kit

Tiny, dependency-free Python building blocks for calling unreliable things (APIs, LLM endpoints, queues):

| Piece | What it does |
|---|---|
| `retry` | Exponential backoff with full jitter, selectable exception types |
| `CircuitBreaker` | closed → open → half-open state machine with a recovery timeout |
| `TokenBucket` | Non-blocking rate limiter |

All time sources (`sleep`, `clock`, `rng`) are injectable, so the tests are instant and deterministic.

```python
from resilience_kit import retry, CircuitBreaker, TokenBucket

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
