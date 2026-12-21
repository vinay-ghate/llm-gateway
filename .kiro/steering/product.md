---
inclusion: always
---

# Product

LLM Gateway is a single OpenAI-compatible HTTP endpoint (`/v1/chat/completions`) in front of many model providers. Clients use one URL and one request format. The gateway decides where each request goes.

## Capabilities (see `docs/ROADMAP.md` for status)

1. Model routing: a client-facing model alias maps to a provider and upstream model.
2. Fallback: if a provider fails, try the next target.
3. Caching: identical requests return a stored response.
4. Rate limits: per-client request and token limits.
5. Cost tracking: token usage multiplied by a price table, stored per client and model.

## Principles

- Compatible first: any OpenAI SDK works by changing `base_url`.
- Each capability is a separate module that can be read and tested alone.
- Local-first development: the reference provider is Ollama (`qwen3:4b-instruct-2507-q4_K_M`). No paid API is needed to develop or test.
- Errors use the OpenAI error format.
