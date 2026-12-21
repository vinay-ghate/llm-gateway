---
name: add-provider
description: Add a new LLM backend (for example OpenAI, Anthropic, vLLM) to the gateway. Use when the user asks to support a new provider type.
---

# Add a provider

1. Read `src/llm_gateway/providers/base.py` (the contract) and `ollama.py` (the reference).
2. Write the failing test first in `tests/unit/test_<name>_provider.py`. Use `httpx.MockTransport`; do not call the network. Cover: success, request translation, HTTP error, connection error, invalid JSON.
3. Create `src/llm_gateway/providers/<name>.py` with a `Provider` subclass.
   - Accept `name`, `base_url`, `timeout_seconds` and an optional injected `client`.
   - Convert every upstream failure into `ProviderError`. Never let `httpx` exceptions escape.
   - Read API keys from environment variables named in config (`api_key_env`), never from the YAML value itself.
4. Register the class in `PROVIDER_TYPES` in `providers/registry.py`.
5. If new config fields are needed, add them to `ProviderConfig` in `config.py` and document them in `docs/CONFIGURATION.md`.
6. Add an example entry to `gateway.example.yaml`.
7. Run `python -m ruff check .` and `python -m pytest -m "not live"`.
8. Commit: `feat(providers): add <name> provider`.
