"""OpenAI-compatible request and response shapes.

Only the fields the gateway reads are declared. Everything else is kept
(`extra="allow"`) and forwarded untouched to the provider.
"""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict


class ChatMessage(BaseModel):
    model_config = ConfigDict(extra="allow")

    role: str
    content: str | list[Any] | None = None


class ChatRequest(BaseModel):
    model_config = ConfigDict(extra="allow")

    model: str
    messages: list[ChatMessage]
    stream: bool = False


class Usage(BaseModel):
    model_config = ConfigDict(extra="allow")

    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0


class ChatResponse(BaseModel):
    model_config = ConfigDict(extra="allow")

    id: str | None = None
    object: str = "chat.completion"
    model: str | None = None
    choices: list[dict[str, Any]]
    usage: Usage | None = None
