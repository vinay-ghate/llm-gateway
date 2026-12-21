# Roadmap

Backlog of epics and stories. Status: `todo`, `doing`, `done`. Sprint plans live in [`sprints/`](sprints/).

## E1 Foundation

| ID | Story | Status | Sprint |
|----|-------|--------|--------|
| S1.1 | Repo, CI, steering, skills, docs | done | 0 |
| S1.2 | Typed YAML config validated at startup | done | 1 |
| S1.3 | Provider contract and Ollama provider | done | 1 |
| S1.4 | OpenAI-compatible `/v1/chat/completions`, `/v1/models`, `/health` | done | 1 |

## E2 Model routing

| ID | Story | Status | Sprint |
|----|-------|--------|--------|
| S2.1 | Route a model alias to a provider and upstream model | done | 1 |
| S2.2 | Unknown model returns an OpenAI-style 404 | done | 1 |

## E3 Fallback

| ID | Story | Status | Sprint |
|----|-------|--------|--------|
| S3.1 | A route lists ordered targets; on `ProviderError`, try the next | done | 2 |
| S3.2 | Retry with limited attempts before moving on | done | 2 |
| S3.3 | Response header reports which target served the request | done | 2 |

Acceptance for S3.1: with target A failing and B healthy, the client gets B's answer with HTTP 200. With all targets failing, the client gets 502 listing each failure.

## E4 Caching

| ID | Story | Status | Sprint |
|----|-------|--------|--------|
| S4.1 | In-memory exact-match cache keyed by model, messages and sampling params | todo | 3 |
| S4.2 | TTL and max size per config | todo | 3 |
| S4.3 | `x-gateway-cache: hit/miss` response header | todo | 3 |
| S4.4 | Skip cache when `temperature > 0` unless enabled | todo | 3 |

## E5 Rate limits

| ID | Story | Status | Sprint |
|----|-------|--------|--------|
| S5.1 | API-key client identification | todo | 4 |
| S5.2 | Requests-per-minute limit per client, HTTP 429 with `Retry-After` | todo | 4 |
| S5.3 | Tokens-per-minute limit per client | todo | 4 |

## E6 Cost tracking

| ID | Story | Status | Sprint |
|----|-------|--------|--------|
| S6.1 | Price table in config (per 1K prompt/completion tokens) | todo | 5 |
| S6.2 | Record usage and cost per request per client and model | todo | 5 |
| S6.3 | `/admin/usage` summary endpoint | todo | 5 |

## E7 Later

Streaming (SSE), OpenAI and Anthropic providers, SQLite persistence, Prometheus metrics, Docker image.