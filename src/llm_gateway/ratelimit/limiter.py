"""Sliding-window rate limiter for requests and tokens, per client."""

from __future__ import annotations

import math
import time
from collections import defaultdict, deque
from collections.abc import Callable

from llm_gateway.config import Limits
from llm_gateway.errors import RateLimitError

WINDOW_SECONDS = 60.0


class RateLimiter:
    """Tracks the last minute of activity for each client.

    Request limits are exact. Token usage is only known after the provider
    answers, so the token limit is soft: a request is refused once the tokens
    already used in the window reach the limit, and one request may overshoot it.
    """

    def __init__(self, clock: Callable[[], float] = time.monotonic) -> None:
        self._clock = clock
        self._requests: dict[str, deque[float]] = defaultdict(deque)
        self._tokens: dict[str, deque[tuple[float, int]]] = defaultdict(deque)

    def acquire(self, client: str, limits: Limits) -> None:
        """Count one request for `client`, or raise `RateLimitError` without counting it."""
        now = self._clock()
        requests, tokens = self._requests[client], self._tokens[client]
        while requests and requests[0] <= now - WINDOW_SECONDS:
            requests.popleft()
        while tokens and tokens[0][0] <= now - WINDOW_SECONDS:
            tokens.popleft()

        if limits.requests_per_minute is not None and len(requests) >= limits.requests_per_minute:
            raise RateLimitError(
                f"request limit of {limits.requests_per_minute}/minute exceeded",
                self._wait(requests[0], now),
            )
        used = sum(amount for _, amount in tokens)
        if limits.tokens_per_minute is not None and used >= limits.tokens_per_minute:
            raise RateLimitError(
                f"token limit of {limits.tokens_per_minute}/minute exceeded",
                self._wait(tokens[0][0], now),
            )
        requests.append(now)

    def record_tokens(self, client: str, amount: int) -> None:
        if amount > 0:
            self._tokens[client].append((self._clock(), amount))

    @staticmethod
    def _wait(oldest: float, now: float) -> int:
        """Whole seconds until `oldest` leaves the window."""
        return max(1, math.ceil(oldest + WINDOW_SECONDS - now))
