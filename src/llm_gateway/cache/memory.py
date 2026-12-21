"""In-memory LRU cache with a per-entry time to live."""

from __future__ import annotations

import time
from collections import OrderedDict
from collections.abc import Callable

from llm_gateway.schemas import ChatResponse


class ResponseCache:
    def __init__(
        self,
        ttl_seconds: float,
        max_entries: int,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        if ttl_seconds <= 0 or max_entries <= 0:
            raise ValueError("ttl_seconds and max_entries must be positive")
        self._ttl = ttl_seconds
        self._max = max_entries
        self._clock = clock
        self._entries: OrderedDict[str, tuple[float, ChatResponse]] = OrderedDict()

    def get(self, key: str) -> ChatResponse | None:
        entry = self._entries.get(key)
        if entry is None:
            return None
        expires_at, response = entry
        if self._clock() >= expires_at:
            del self._entries[key]
            return None
        self._entries.move_to_end(key)
        return response.model_copy(deep=True)  # callers may mutate their copy

    def put(self, key: str, response: ChatResponse) -> None:
        self._entries[key] = (self._clock() + self._ttl, response.model_copy(deep=True))
        self._entries.move_to_end(key)
        while len(self._entries) > self._max:
            self._entries.popitem(last=False)
