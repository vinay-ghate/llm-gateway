"""The request pipeline. The HTTP layer calls this; features plug in here.

Order: rate limit -> cache lookup -> route with fallback -> cache store -> cost record.
The caller is already authenticated; the service receives a `Client`.
"""

from __future__ import annotations

from dataclasses import dataclass

from llm_gateway.auth.clients import ANONYMOUS, Client
from llm_gateway.cache.keys import is_cacheable, make_key
from llm_gateway.cache.memory import ResponseCache
from llm_gateway.cost.pricing import PriceTable
from llm_gateway.cost.tracker import UsageTracker
from llm_gateway.ratelimit.limiter import RateLimiter
from llm_gateway.routing.fallback import call_with_fallback
from llm_gateway.routing.router import Router
from llm_gateway.schemas import ChatRequest, ChatResponse


@dataclass
class ChatResult:
    response: ChatResponse
    provider_name: str
    cache_status: str | None  # "hit", "miss", "bypass", or None when caching is off
    cost_usd: float = 0.0


class GatewayService:
    def __init__(
        self,
        router: Router,
        cache: ResponseCache | None = None,
        cache_nonzero_temperature: bool = False,
        limiter: RateLimiter | None = None,
        prices: PriceTable | None = None,
        tracker: UsageTracker | None = None,
    ) -> None:
        self._prices = prices or PriceTable({})
        self._tracker = tracker
        self._limiter = limiter
        self._router = router
        self._cache = cache
        self._cache_nonzero_temperature = cache_nonzero_temperature

    @property
    def tracker(self) -> UsageTracker | None:
        return self._tracker

    @property
    def router(self) -> Router:
        return self._router

    async def chat(self, request: ChatRequest, client: Client = ANONYMOUS) -> ChatResult:
        if self._limiter is not None:
            self._limiter.acquire(client.name, client.limits)
        cache_status: str | None = None
        key = ""
        if self._cache is not None:
            if is_cacheable(request, self._cache_nonzero_temperature):
                key = make_key(request)
                cached = self._cache.get(key)
                if cached is not None:
                    cached.model = request.model
                    if self._tracker is not None:
                        self._tracker.record_cache_hit(client.name, request.model)
                    return ChatResult(cached, "cache", "hit")
                cache_status = "miss"
            else:
                cache_status = "bypass"

        targets = self._router.resolve(request.model)
        result = await call_with_fallback(
            targets, request, self._router.max_attempts(request.model)
        )
        response = result.response
        response.model = request.model  # report the name the client asked for
        if self._limiter is not None and response.usage is not None:
            self._limiter.record_tokens(client.name, response.usage.total_tokens)
        if self._cache is not None and cache_status == "miss":
            self._cache.put(key, response)
        cost = self._prices.cost(request.model, response.usage)
        if self._tracker is not None:
            self._tracker.record(client.name, request.model, response.usage, cost)
        return ChatResult(response, result.target.provider.name, cache_status, cost)
