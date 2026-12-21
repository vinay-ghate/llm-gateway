"""Fallback: try each target in order until one answers."""

from __future__ import annotations

from dataclasses import dataclass

from llm_gateway.errors import AllTargetsFailedError, ProviderError
from llm_gateway.routing.router import Target
from llm_gateway.schemas import ChatRequest, ChatResponse


@dataclass(frozen=True)
class FallbackResult:
    response: ChatResponse
    target: Target  # the target that actually answered


async def call_with_fallback(
    targets: list[Target], request: ChatRequest, max_attempts: int = 1
) -> FallbackResult:
    """Call targets in order. Each gets up to `max_attempts` tries on ProviderError.

    Only ProviderError triggers a retry or fallback. Other exceptions are bugs
    and propagate, so they are never hidden behind a "successful" fallback.
    """
    failures: list[str] = []
    for target in targets:
        for attempt in range(1, max_attempts + 1):
            try:
                response = await target.provider.chat(request, target.upstream_model)
            except ProviderError as exc:
                failures.append(f"{target.provider.name} (attempt {attempt}): {exc.message}")
            else:
                return FallbackResult(response=response, target=target)
    raise AllTargetsFailedError("all targets failed: " + "; ".join(failures))
