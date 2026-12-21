"""Cache keys and the rule for which requests may be cached."""

from __future__ import annotations

import hashlib
import json

from llm_gateway.schemas import ChatRequest


def make_key(request: ChatRequest) -> str:
    """Hash everything that can change the answer. `stream` is excluded."""
    payload = request.model_dump(exclude_none=True, exclude={"stream"})
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(canonical.encode()).hexdigest()


def is_cacheable(request: ChatRequest, allow_nonzero_temperature: bool = False) -> bool:
    """Only deterministic requests are cached unless the operator opts in.

    A missing temperature means the provider's default, which is usually random,
    so it counts as non-deterministic.
    """
    if allow_nonzero_temperature:
        return True
    return (request.model_extra or {}).get("temperature") == 0
