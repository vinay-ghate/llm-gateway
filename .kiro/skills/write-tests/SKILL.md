---
name: write-tests
description: Write unit and integration tests for the gateway following project conventions. Use when adding or changing behavior, or when asked to test something.
---

# Write tests

- Unit tests live in `tests/unit/`, mirror the module name, and never touch the network.
- Name tests as behavior: `test_unknown_model_returns_openai_style_404`.
- One behavior per test. Arrange, act, assert, with no logic in the test.
- Fakes over mocks: use `FakeProvider` from `tests/conftest.py` for gateway logic, `httpx.MockTransport` for provider HTTP.
- API tests use `fastapi.testclient.TestClient(create_app(config, providers={...}))`.
- Cover the failure path of every feature, not just success.
- Time-dependent code (rate limits, cache TTL) takes an injectable clock. Never use `sleep` in tests.
- Live tests go in `tests/integration/`, carry `@pytest.mark.live`, and skip themselves when Ollama is absent.
- Commands: `python -m pytest -m "not live"` (fast) and `python -m pytest` (everything).
