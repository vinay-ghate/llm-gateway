---
inclusion: always
---

# Structure and conventions

Stack: Python 3.11+, FastAPI, httpx, pydantic v2, pytest, ruff.

```
src/llm_gateway/
  api/app.py          HTTP only. No business logic.
  config.py           YAML -> typed config, validated at startup.
  schemas.py          OpenAI-compatible request/response models.
  errors.py           GatewayError subclasses (status code + code).
  service.py          Request pipeline. Features plug in here.
  auth/               API key -> Client.
  cost/               Price table and usage ledger.
  ratelimit/          Sliding-window request and token limits.
  cache/              Key rules and the in-memory LRU+TTL store.
  providers/          One file per backend. base.py is the contract.
  routing/            Alias -> provider/model resolution.
tests/unit/           Fast, no network. Use FakeProvider / httpx.MockTransport.
tests/integration/    Needs real Ollama. Marked `live`, auto-skipped when absent.
docs/                 Architecture, ADRs, roadmap, sprints.
```

## Rules

- One concern per module. A new capability gets its own package (`cache/`, `ratelimit/`, `cost/`) and plugs into the request flow in `service.py` with the fewest lines possible.
- Providers never import routing, cache, or limits.
- Raise a `GatewayError` subclass for anything a client can cause or observe. Never return ad-hoc error dicts.
- Config is validated at startup (`extra="forbid"`). Fail early with a message that says what to fix.
- Type hints on all public functions. A short docstring says why the module exists, not what each line does.
- Secrets come from environment variables, never from committed files. `gateway.yaml` is git-ignored; `gateway.example.yaml` is the template.
- Run before every commit: `python -m ruff check .` and `python -m pytest -m "not live"`.
