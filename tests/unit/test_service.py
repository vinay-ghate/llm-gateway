from llm_gateway.cache.memory import ResponseCache
from llm_gateway.config import GatewayConfig
from llm_gateway.routing.router import Router
from llm_gateway.schemas import ChatRequest
from llm_gateway.service import GatewayService
from tests.conftest import FakeProvider


def make_service(provider, cache=None, allow_nonzero=False) -> GatewayService:
    config = GatewayConfig.model_validate(
        {
            "providers": {"p1": {"type": "ollama", "base_url": "x"}},
            "routes": {"fast": {"provider": "p1", "model": "real"}},
        }
    )
    return GatewayService(
        Router(config.routes, {"p1": provider}),
        cache=cache,
        cache_nonzero_temperature=allow_nonzero,
    )


def req(**extra) -> ChatRequest:
    return ChatRequest(model="fast", messages=[{"role": "user", "content": "hi"}], **extra)


async def test_without_cache_every_call_reaches_provider():
    provider = FakeProvider("p1")
    service = make_service(provider)
    await service.chat(req(temperature=0))
    result = await service.chat(req(temperature=0))
    assert len(provider.calls) == 2
    assert result.cache_status is None


async def test_second_identical_call_is_served_from_cache():
    provider = FakeProvider("p1")
    service = make_service(provider, cache=ResponseCache(60, 10))
    first = await service.chat(req(temperature=0))
    second = await service.chat(req(temperature=0))
    assert (first.cache_status, second.cache_status) == ("miss", "hit")
    assert len(provider.calls) == 1
    assert second.response.model == "fast"
    assert second.provider_name == "cache"


async def test_uncacheable_request_bypasses_cache():
    provider = FakeProvider("p1")
    service = make_service(provider, cache=ResponseCache(60, 10))
    await service.chat(req(temperature=0.9))
    result = await service.chat(req(temperature=0.9))
    assert len(provider.calls) == 2
    assert result.cache_status == "bypass"


async def test_failures_are_not_cached():
    provider = FakeProvider("p1", fail_times=1)
    service = make_service(provider, cache=ResponseCache(60, 10))
    try:
        await service.chat(req(temperature=0))
    except Exception:
        pass
    result = await service.chat(req(temperature=0))
    assert result.cache_status == "miss"
    assert len(provider.calls) == 2
