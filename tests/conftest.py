"""Shared test helpers."""

from __future__ import annotations

import pytest

from llm_gateway.config import GatewayConfig
from llm_gateway.errors import ProviderError
from llm_gateway.providers.base import Provider
from llm_gateway.schemas import ChatRequest, ChatResponse


class FakeProvider(Provider):
    """In-memory provider. Records calls; can be told to fail."""

    def __init__(self, name: str = "fake", fail: bool = False) -> None:
        super().__init__(name)
        self.fail = fail
        self.calls: list[tuple[ChatRequest, str]] = []

    async def chat(self, request: ChatRequest, upstream_model: str) -> ChatResponse:
        self.calls.append((request, upstream_model))
        if self.fail:
            raise ProviderError(f"provider '{self.name}' is down")
        return ChatResponse(
            id="chatcmpl-test",
            model=upstream_model,
            choices=[{"index": 0, "message": {"role": "assistant", "content": "hi"}}],
        )


@pytest.fixture
def config() -> GatewayConfig:
    return GatewayConfig.model_validate(
        {
            "providers": {"p1": {"type": "ollama", "base_url": "http://x"}},
            "routes": {"fast": {"provider": "p1", "model": "real-model"}},
        }
    )
