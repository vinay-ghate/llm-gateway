"""The provider contract. Every backend (Ollama, OpenAI, ...) implements this."""

from __future__ import annotations

from abc import ABC, abstractmethod

from llm_gateway.schemas import ChatRequest, ChatResponse


class Provider(ABC):
    """A backend that can answer chat requests.

    Providers know nothing about routing, caching or limits. They translate one
    request into one upstream call and raise `ProviderError` on any failure.
    """

    def __init__(self, name: str) -> None:
        self.name = name

    @abstractmethod
    async def chat(self, request: ChatRequest, upstream_model: str) -> ChatResponse:
        """Send `request` to the backend using `upstream_model` as the model name."""

    async def aclose(self) -> None:
        """Release network resources. Override when the provider holds any."""
        return None
