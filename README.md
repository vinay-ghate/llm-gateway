# LLM Gateway

One OpenAI-compatible endpoint in front of many model providers. Planned capabilities: model routing, fallback, caching, rate limits, cost tracking. See the [roadmap](docs/ROADMAP.md) for status.

| Capability | Status |
|------------|--------|
| Model routing | done |
| Fallback | done |
| Caching | done (off by default) |
| Rate limits and API keys | done |
| Cost tracking | done |

## Quick start

Requires Python 3.11+ and [Ollama](https://ollama.com) with a pulled model.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
Copy-Item gateway.example.yaml gateway.yaml   # edit the model name if needed
llm-gateway                                   # listens on 127.0.0.1:8000
```

Call it with any OpenAI client, or curl:

```bash
curl http://127.0.0.1:8000/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{"model":"fast","messages":[{"role":"user","content":"Say pong"}]}'
```

```python
from openai import OpenAI

client = OpenAI(base_url="http://127.0.0.1:8000/v1", api_key="unused")
print(client.chat.completions.create(model="fast", messages=[{"role": "user", "content": "hi"}]))
```

## Endpoints

| Method | Path | Purpose |
|--------|------|---------|
| GET | `/health` | Liveness and version |
| GET | `/v1/models` | Configured model aliases |
| GET | `/admin/usage` | Usage and cost per client and model (only if `admin` is configured) |
| POST | `/v1/chat/completions` | Chat (non-streaming for now) |

## Response headers

| Header | Meaning |
|--------|---------|
| `x-gateway-provider` | Provider that answered, or `cache` |
| `x-gateway-cache` | `hit`, `miss` or `bypass` (only when the cache is on) |
| `x-gateway-cost-usd` | Cost of this request, 0 for cache hits and unpriced models |

## Development

```powershell
python -m ruff check .
python -m pytest -m "not live"   # fast, no network
python -m pytest                 # also runs the live Ollama test if available
```

## Documentation

- [Architecture](docs/ARCHITECTURE.md)
- [Configuration](docs/CONFIGURATION.md)
- [Contributing](CONTRIBUTING.md)
- [Roadmap](docs/ROADMAP.md), [sprints](docs/sprints/), [ADRs](docs/adr/)

## License

MIT