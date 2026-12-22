import pytest

from llm_gateway.config import Limits
from llm_gateway.errors import RateLimitError
from llm_gateway.ratelimit.limiter import RateLimiter


class Clock:
    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now


@pytest.fixture
def clock() -> Clock:
    return Clock()


def test_no_limits_never_blocks(clock):
    limiter = RateLimiter(clock)
    for _ in range(1000):
        limiter.acquire("a", Limits())


def test_request_limit_blocks_after_n_requests(clock):
    limiter = RateLimiter(clock)
    limits = Limits(requests_per_minute=2)
    limiter.acquire("a", limits)
    limiter.acquire("a", limits)
    with pytest.raises(RateLimitError):
        limiter.acquire("a", limits)


def test_retry_after_is_seconds_until_oldest_request_leaves_window(clock):
    limiter = RateLimiter(clock)
    limits = Limits(requests_per_minute=1)
    limiter.acquire("a", limits)
    clock.now += 20
    with pytest.raises(RateLimitError) as exc:
        limiter.acquire("a", limits)
    assert exc.value.retry_after == 40
    assert exc.value.headers == {"Retry-After": "40"}
    assert exc.value.status_code == 429


def test_window_slides(clock):
    limiter = RateLimiter(clock)
    limits = Limits(requests_per_minute=1)
    limiter.acquire("a", limits)
    clock.now += 61
    limiter.acquire("a", limits)  # old request has left the window


def test_clients_are_independent(clock):
    limiter = RateLimiter(clock)
    limits = Limits(requests_per_minute=1)
    limiter.acquire("a", limits)
    limiter.acquire("b", limits)


def test_blocked_request_does_not_consume_quota(clock):
    limiter = RateLimiter(clock)
    limits = Limits(requests_per_minute=1)
    limiter.acquire("a", limits)
    for _ in range(3):
        with pytest.raises(RateLimitError):
            limiter.acquire("a", limits)
    clock.now += 61
    limiter.acquire("a", limits)


def test_token_limit_blocks_once_budget_is_spent(clock):
    limiter = RateLimiter(clock)
    limits = Limits(tokens_per_minute=100)
    limiter.acquire("a", limits)
    limiter.record_tokens("a", 100)
    with pytest.raises(RateLimitError, match="token"):
        limiter.acquire("a", limits)


def test_tokens_free_up_after_window(clock):
    limiter = RateLimiter(clock)
    limits = Limits(tokens_per_minute=100)
    limiter.record_tokens("a", 100)
    clock.now += 61
    limiter.acquire("a", limits)


def test_token_retry_after_points_to_oldest_usage(clock):
    limiter = RateLimiter(clock)
    limits = Limits(tokens_per_minute=10)
    limiter.record_tokens("a", 10)
    clock.now += 15
    with pytest.raises(RateLimitError) as exc:
        limiter.acquire("a", limits)
    assert exc.value.retry_after == 45
