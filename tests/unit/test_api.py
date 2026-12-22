import pytest
from fastapi.testclient import TestClient

from llm_gateway.api.app import create_app
from llm_gateway.config import GatewayConfig
from tests.conftest import FakeProvider

BODY = {"model": "fast", "messages": [{"role": "user", "content": "hello"}]}


@pytest.fixture
def provider() -> FakeProvider:
    return FakeProvider("p1")


@pytest.fixture
def client(config, provider):
    with TestClient(create_app(config, providers={"p1": provider})) as c:
        yield c


def test_health(client):
    assert client.get("/health").json()["status"] == "ok"


def test_lists_configured_models(client):
    data = client.get("/v1/models").json()["data"]
    assert [m["id"] for m in data] == ["fast"]


def test_chat_routes_to_provider_and_reports_client_model_name(client, provider):
    response = client.post("/v1/chat/completions", json=BODY)
    assert response.status_code == 200
    assert response.json()["model"] == "fast"
    assert response.json()["choices"][0]["message"]["content"] == "hi"
    assert provider.calls[0][1] == "real-model"


def test_unknown_model_returns_openai_style_404(client):
    response = client.post("/v1/chat/completions", json={**BODY, "model": "nope"})
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "model_not_found"


def test_provider_failure_returns_502(config):
    app = create_app(config, providers={"p1": FakeProvider("p1", fail=True)})
    with TestClient(app) as client:
        response = client.post("/v1/chat/completions", json=BODY)
    assert response.status_code == 502
    assert response.json()["error"]["code"] == "all_targets_failed"


def test_streaming_is_rejected_for_now(client):
    response = client.post("/v1/chat/completions", json={**BODY, "stream": True})
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "unsupported_feature"


def test_invalid_body_is_422(client):
    assert client.post("/v1/chat/completions", json={"model": "fast"}).status_code == 422


def test_fallback_serves_from_second_target_and_reports_it():
    from llm_gateway.config import GatewayConfig

    cfg = GatewayConfig.model_validate(
        {
            "providers": {
                "a": {"type": "ollama", "base_url": "x"},
                "b": {"type": "ollama", "base_url": "x"},
            },
            "routes": {
                "fast": {
                    "targets": [{"provider": "a", "model": "ma"}, {"provider": "b", "model": "mb"}]
                }
            },
        }
    )
    providers = {"a": FakeProvider("a", fail=True), "b": FakeProvider("b")}
    with TestClient(create_app(cfg, providers=providers)) as client:
        response = client.post("/v1/chat/completions", json=BODY)
    assert response.status_code == 200
    assert response.headers["x-gateway-provider"] == "b"


def test_all_targets_failing_returns_502_with_details(config):
    app = create_app(config, providers={"p1": FakeProvider("p1", fail=True)})
    with TestClient(app) as client:
        response = client.post("/v1/chat/completions", json=BODY)
    assert response.status_code == 502
    assert response.json()["error"]["code"] == "all_targets_failed"
    assert "p1" in response.json()["error"]["message"]


def test_cache_header_and_single_upstream_call(config):
    config.cache.enabled = True
    provider = FakeProvider("p1")
    body = {**BODY, "temperature": 0}
    with TestClient(create_app(config, providers={"p1": provider})) as client:
        first = client.post("/v1/chat/completions", json=body)
        second = client.post("/v1/chat/completions", json=body)
    assert first.headers["x-gateway-cache"] == "miss"
    assert second.headers["x-gateway-cache"] == "hit"
    assert second.headers["x-gateway-provider"] == "cache"
    assert second.json() == first.json()
    assert len(provider.calls) == 1


def test_no_cache_header_when_cache_disabled(client):
    response = client.post("/v1/chat/completions", json=BODY)
    assert "x-gateway-cache" not in response.headers


def auth_app(**limits):
    config = GatewayConfig.model_validate(
        {
            "providers": {"p1": {"type": "ollama", "base_url": "http://x"}},
            "routes": {"fast": {"provider": "p1", "model": "real-model"}},
            "clients": {"alice": {"api_key_env": "KEY_A", **limits}},
        }
    )
    return create_app(config, providers={"p1": FakeProvider("p1")}, environ={"KEY_A": "secret-a"})


def test_api_key_required_when_clients_configured():
    with TestClient(auth_app()) as client:
        assert client.post("/v1/chat/completions", json=BODY).status_code == 401
        assert client.get("/v1/models").status_code == 401
        assert client.get("/health").status_code == 200  # health stays open
        ok = client.post(
            "/v1/chat/completions", json=BODY, headers={"Authorization": "Bearer secret-a"}
        )
    assert ok.status_code == 200


def test_rate_limit_returns_429_with_retry_after():
    headers = {"Authorization": "Bearer secret-a"}
    with TestClient(auth_app(requests_per_minute=1)) as client:
        assert client.post("/v1/chat/completions", json=BODY, headers=headers).status_code == 200
        blocked = client.post("/v1/chat/completions", json=BODY, headers=headers)
    assert blocked.status_code == 429
    assert blocked.json()["error"]["code"] == "rate_limit_exceeded"
    assert int(blocked.headers["retry-after"]) >= 1


def cost_app(**extra):
    config = GatewayConfig.model_validate(
        {
            "providers": {"p1": {"type": "ollama", "base_url": "http://x"}},
            "routes": {"fast": {"provider": "p1", "model": "real-model"}},
            **extra,
        }
    )
    return create_app(config, providers={"p1": FakeProvider("p1")}, environ={"ADMIN": "adm"})


def test_usage_endpoint_does_not_exist_without_admin_config():
    with TestClient(cost_app()) as client:
        assert client.get("/admin/usage").status_code == 404


def test_usage_endpoint_requires_admin_key_and_reports_requests():
    app = cost_app(admin={"api_key_env": "ADMIN"})
    with TestClient(app) as client:
        client.post("/v1/chat/completions", json=BODY)
        assert client.get("/admin/usage").status_code == 401
        assert (
            client.get("/admin/usage", headers={"Authorization": "Bearer nope"}).status_code == 401
        )
        data = client.get("/admin/usage", headers={"Authorization": "Bearer adm"}).json()
    assert data["usage"][0]["client"] == "anonymous"
    assert data["usage"][0]["requests"] == 1


def test_cost_header_is_present(client):
    response = client.post("/v1/chat/completions", json=BODY)
    assert response.headers["x-gateway-cost-usd"] == "0.000000"
