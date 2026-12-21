"""Runs against a real local Ollama. Skipped automatically if it is not running."""

import httpx
import pytest
from fastapi.testclient import TestClient

from llm_gateway.api.app import create_app
from llm_gateway.config import GatewayConfig

MODEL = "qwen3:4b-instruct-2507-q4_K_M"


def ollama_has_model() -> bool:
    try:
        tags = httpx.get("http://localhost:11434/api/tags", timeout=2).json()
        return any(m["name"] == MODEL for m in tags["models"])
    except Exception:
        return False


pytestmark = [
    pytest.mark.live,
    pytest.mark.skipif(not ollama_has_model(), reason=f"Ollama with {MODEL} not available"),
]


def test_end_to_end_chat_through_gateway():
    config = GatewayConfig.model_validate(
        {
            "providers": {"o": {"type": "ollama", "base_url": "http://localhost:11434"}},
            "routes": {"fast": {"provider": "o", "model": MODEL}},
        }
    )
    with TestClient(create_app(config)) as client:
        response = client.post(
            "/v1/chat/completions",
            json={
                "model": "fast",
                "messages": [{"role": "user", "content": "Reply with the single word: pong"}],
                "max_tokens": 20,
            },
        )
    assert response.status_code == 200
    body = response.json()
    assert body["model"] == "fast"
    assert body["choices"][0]["message"]["content"].strip()
