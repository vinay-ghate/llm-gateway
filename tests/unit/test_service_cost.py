from llm_gateway.cache.memory import ResponseCache
from llm_gateway.config import GatewayConfig
from llm_gateway.cost.pricing import PriceTable
from llm_gateway.cost.tracker import UsageTracker
from llm_gateway.routing.router import Router
from llm_gateway.schemas import ChatRequest, ChatResponse, Usage
from llm_gateway.service import GatewayService
from tests.conftest import FakeProvider


class UsageProvider(FakeProvider):
    async def chat(self, request, upstream_model):
        await super().chat(request, upstream_model)
        return ChatResponse(
            choices=[{"message": {"role": "assistant", "content": "x"}}],
            usage=Usage(prompt_tokens=1000, completion_tokens=1000, total_tokens=2000),
        )


def make(cache=None):
    config = GatewayConfig.model_validate(
        {
            "providers": {"p1": {"type": "ollama", "base_url": "x"}},
            "routes": {"fast": {"provider": "p1", "model": "m"}},
            "prices": {"fast": {"prompt_per_1k": 1.0, "completion_per_1k": 2.0}},
        }
    )
    tracker = UsageTracker()
    service = GatewayService(
        Router(config.routes, {"p1": UsageProvider("p1")}),
        cache=cache,
        prices=PriceTable(config.prices),
        tracker=tracker,
    )
    return service, tracker


def req():
    return ChatRequest(model="fast", messages=[{"role": "user", "content": "hi"}], temperature=0)


async def test_cost_is_computed_returned_and_recorded():
    service, tracker = make()
    result = await service.chat(req())
    assert result.cost_usd == 3.0
    (row,) = tracker.summary()
    assert row["client"] == "anonymous"
    assert row["cost_usd"] == 3.0
    assert row["total_tokens"] == 2000


async def test_cache_hit_costs_nothing():
    service, tracker = make(cache=ResponseCache(60, 10))
    await service.chat(req())
    second = await service.chat(req())
    assert second.cost_usd == 0.0
    (row,) = tracker.summary()
    assert row["requests"] == 2
    assert row["cache_hits"] == 1
    assert row["cost_usd"] == 3.0
