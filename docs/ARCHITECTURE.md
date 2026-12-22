# Architecture

## Request flow (current)

```
client --> POST /v1/chat/completions
             |  api/app.py        parse and validate (schemas.py), set headers
             v
           auth/                  API key -> client (401 if invalid)
             v
           service.py             the pipeline, in order:
             |  ratelimit/        per-client request/token limits (429)
             |  cache/            lookup (hit returns here), store on success
             v
           routing/router.py      alias -> ordered targets
             v
           routing/fallback.py    try targets in order, retry per max_attempts
             v
           providers/<type>.py    one upstream HTTP call
             v
           response (model name rewritten to the alias the client used)
```

Pipeline order in `service.py`: rate limit, cache lookup, route with fallback, cache store, cost record. `GET /admin/usage` reads the usage ledger.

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
| `service.py` | Request pipeline: cache, then routing with fallback | `cache`, `routing`, `schemas` |
| `auth/clients.py` | Bearer key to `Client`, constant-time compare | `config`, `errors` |
| `ratelimit/limiter.py` | Sliding-window limiter, injectable clock | `config`, `errors` |
| `cost/pricing.py` | Usage to USD using the price table | `config`, `schemas` |
| `cost/tracker.py` | In-memory ledger per client and model | `schemas` |
| `auth/admin.py` | Admin key check | `config`, `errors` |
| `cache/keys.py` | Cache key and cacheability rule | `schemas` |
| `cache/memory.py` | In-memory LRU cache with TTL, injectable clock | `schemas` |
| `routing/router.py` | Resolve a model alias to ordered targets | `config`, `providers.base`, `errors` |
| `routing/fallback.py` | Retry and fall back across targets | `router`, `schemas`, `errors` |

Rules: providers never import routing. Future feature packages (`cache/`, `ratelimit/`, `cost/`) never import `api/`.

## Errors

All failures are `GatewayError` subclasses rendered as `{"error": {"message", "type", "code"}}`.

| Error | HTTP | When |
|-------|------|------|
| `ModelNotFoundError` | 404 | alias not in `routes` |
| `UnsupportedFeatureError` | 400 | e.g. `stream: true` |
| `ProviderError` | 502 | one upstream call failed: unreachable, timed out, non-2xx, or bad JSON |
| `AuthenticationError` | 401 | missing or invalid API key |
| `RateLimitError` | 429 | client over its limit; sets `Retry-After` |
| `AllTargetsFailedError` | 502 | every target of a route failed; message lists each |

Invalid request bodies return FastAPI's 422.

## Testing approach

Unit tests use `FakeProvider` and `httpx.MockTransport`, so they run offline. The live test in `tests/integration/` calls real Ollama and skips itself when it is absent.

See [ADR 0001](adr/0001-python-fastapi-openai-compatible.md).