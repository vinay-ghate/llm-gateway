# Architecture

## Request flow (current)

```
client --> POST /v1/chat/completions
             |  api/app.py        parse and validate (schemas.py)
             v
           routing/router.py      alias -> (provider, upstream model)
             v
           providers/<type>.py    one upstream HTTP call
             v
           response (model name rewritten to the alias the client used)
```

Planned stages slot into this flow in this order: rate limit, cache lookup, route with fallback, cost recording.

## Modules

| Module | Responsibility | May import |
|--------|----------------|------------|
| `api/app.py` | HTTP endpoints, error rendering | everything below |
| `config.py` | Load and validate YAML | `errors` |
| `schemas.py` | OpenAI-shaped request and response models | pydantic |
| `errors.py` | `GatewayError` types with HTTP status | nothing |
| `providers/base.py` | `Provider` contract | `schemas`, `errors` |
| `providers/ollama.py` | Ollama backend via its `/v1` API | `base`, `schemas`, `errors` |
| `providers/registry.py` | Config entry -> provider object | `config`, `providers` |
| `routing/router.py` | Resolve a model alias | `config`, `providers.base`, `errors` |

Rules: providers never import routing. Future feature packages (`cache/`, `ratelimit/`, `cost/`) never import `api/`.

## Errors

All failures are `GatewayError` subclasses rendered as `{"error": {"message", "type", "code"}}`.

| Error | HTTP | When |
|-------|------|------|
| `ModelNotFoundError` | 404 | alias not in `routes` |
| `UnsupportedFeatureError` | 400 | e.g. `stream: true` |
| `ProviderError` | 502 | upstream unreachable, timed out, non-2xx, or bad JSON |

Invalid request bodies return FastAPI's 422.

## Testing approach

Unit tests use `FakeProvider` and `httpx.MockTransport`, so they run offline. The live test in `tests/integration/` calls real Ollama and skips itself when it is absent.

See [ADR 0001](adr/0001-python-fastapi-openai-compatible.md).