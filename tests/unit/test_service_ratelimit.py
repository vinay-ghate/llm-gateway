import pytest

from llm_gateway.auth.clients import Client
from llm_gateway.config import GatewayConfig, Limits
from llm_gateway.errors import RateLimitError
from llm_gateway.ratelimit.limiter import RateLimiter
from llm_gateway.routing.router import Router
from llm_gateway.schemas import ChatRequest, ChatResponse, Usage
from llm_gateway.service import GatewayService
from tests.conftest import FakeProvider


class UsageProvider(FakeProvider):
    """Reports a fixed token usage on every answer."""

    def __init__(self, tokens: int) -> None:
        super().__init__("p1")
        self.tokens = tokens

    async def chat(self, request, upstream_model):
        response = await super().chat(request, upstream_model)
        return ChatResponse(choices=response.choices, usage=Usage(total_tokens=self.tokens))


def make_service(provider) -> GatewayService:
    config = GatewayConfig.model_validate(
        {
            "providers": {"p1": {"type": "ollama", "base_url": "x"}},
            "routes": {"fast": {"provider": "p1", "model": "m"}},
        }
    )
    return GatewayService(Router(config.routes, {"p1": provider}), limiter=RateLimiter())


def req() -> ChatRequest:
    return ChatRequest(model="fast", messages=[{"role": "user", "content": "hi"}])


async def test_request_limit_applies_per_client():
    service = make_service(FakeProvider("p1"))
    alice = Client("alice", Limits(requests_per_minute=1))
    bob = Client("bob", Limits(requests_per_minute=1))
    await service.chat(req(), alice)
    await service.chat(req(), bob)
    with pytest.raises(RateLimitError):
        await service.chat(req(), alice)


async def test_response_usage_counts_toward_token_limit():
    service = make_service(UsageProvider(tokens=500))
    client = Client("alice", Limits(tokens_per_minute=500))
    await service.chat(req(), client)
    with pytest.raises(RateLimitError, match="token"):
        await service.chat(req(), client)


async def test_provider_failure_still_counts_as_a_request():
    service = make_service(FakeProvider("p1", fail=True))
    client = Client("alice", Limits(requests_per_minute=1))
    with pytest.raises(Exception, match="all targets failed"):
        await service.chat(req(), client)
    with pytest.raises(RateLimitError):
        await service.chat(req(), client)
