"""Ollama provider.

Ollama serves an OpenAI-compatible API under /v1, so the request is forwarded
with only the model name replaced.
"""

from __future__ import annotations

import httpx

from llm_gateway.errors import ProviderError
from llm_gateway.providers.base import Provider
from llm_gateway.schemas import ChatRequest, ChatResponse


class OllamaProvider(Provider):
    def __init__(
        self,
        name: str,
        base_url: str,
        timeout_seconds: float = 120.0,
        client: httpx.AsyncClient | None = None,
    ) -> None:
        super().__init__(name)
        # `client` can be injected so tests run without a network.
        self._client = client or httpx.AsyncClient(
            base_url=base_url.rstrip("/"), timeout=timeout_seconds
        )

    async def chat(self, request: ChatRequest, upstream_model: str) -> ChatResponse:
        payload = request.model_dump(exclude_none=True)
        payload["model"] = upstream_model
        try:
            response = await self._client.post("/v1/chat/completions", json=payload)
            response.raise_for_status()
            return ChatResponse.model_validate(response.json())
        except httpx.HTTPStatusError as exc:
            raise ProviderError(
                f"provider '{self.name}' returned HTTP {exc.response.status_code}: "
                f"{exc.response.text[:200]}"
            ) from exc
        except (httpx.HTTPError, ValueError) as exc:
            raise ProviderError(f"provider '{self.name}' failed: {exc!r}") from exc

    async def aclose(self) -> None:
        await self._client.aclose()
