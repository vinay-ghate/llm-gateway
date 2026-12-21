import json

import httpx
import pytest

from llm_gateway.errors import ProviderError
from llm_gateway.providers.ollama import OllamaProvider
from llm_gateway.schemas import ChatRequest

REQUEST = ChatRequest(model="fast", messages=[{"role": "user", "content": "hi"}], temperature=0.2)


def make_provider(handler) -> OllamaProvider:
    client = httpx.AsyncClient(transport=httpx.MockTransport(handler), base_url="http://ollama")
    return OllamaProvider("local", "http://ollama", client=client)


async def test_forwards_request_with_upstream_model_name():
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["path"] = request.url.path
        seen["body"] = json.loads(request.content)
        return httpx.Response(
            200,
            json={"choices": [{"message": {"role": "assistant", "content": "yo"}}]},
        )

    response = await make_provider(handler).chat(REQUEST, "qwen3:4b")

    assert seen["path"] == "/v1/chat/completions"
    assert seen["body"]["model"] == "qwen3:4b"
    assert seen["body"]["temperature"] == 0.2  # extra fields pass through
    assert response.choices[0]["message"]["content"] == "yo"


async def test_http_error_becomes_provider_error():
    provider = make_provider(lambda r: httpx.Response(500, text="boom"))
    with pytest.raises(ProviderError, match="HTTP 500"):
        await provider.chat(REQUEST, "m")


async def test_connection_failure_becomes_provider_error():
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("refused")

    with pytest.raises(ProviderError, match="failed"):
        await make_provider(handler).chat(REQUEST, "m")


async def test_invalid_json_becomes_provider_error():
    provider = make_provider(lambda r: httpx.Response(200, text="not json"))
    with pytest.raises(ProviderError):
        await provider.chat(REQUEST, "m")
