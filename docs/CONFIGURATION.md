# Configuration

The gateway reads a YAML file, in this order: `--config <path>`, `$GATEWAY_CONFIG`, `./gateway.yaml`. Unknown keys are rejected at startup.

## `providers`

Map of provider name to settings.

| Field | Required | Default | Meaning |
|-------|----------|---------|---------|
| `type` | yes | | Backend type. Supported: `ollama` |
| `base_url` | yes | | Backend root URL, e.g. `http://localhost:11434` |
| `timeout_seconds` | no | `120` | Per-request timeout |

## `routes`

Map of client-facing model name to an ordered list of targets. The first target is preferred; the rest are fallbacks.

| Field | Required | Default | Meaning |
|-------|----------|---------|---------|
| `targets` | yes* | | List of `{provider, model}`. `provider` must match a key in `providers` |
| `max_attempts` | no | `1` | Tries per target before moving to the next one |
| `provider`, `model` | | | Shorthand for a single target. Do not combine with `targets` |

Only provider failures (`ProviderError`) cause a retry or fallback. If every target fails, the client gets HTTP 502 with code `all_targets_failed` listing each failure.

## `cache`

Exact-match response cache, held in memory (lost on restart). Off by default.

| Field | Default | Meaning |
|-------|---------|---------|
| `enabled` | `false` | Turn the cache on |
| `ttl_seconds` | `300` | How long an entry lives |
| `max_entries` | `1000` | Least recently used entries are evicted beyond this |
| `cache_nonzero_temperature` | `false` | Also cache requests that are not deterministic |

The key hashes the model alias, messages and every other request field except `stream`. By default only requests with `temperature: 0` are cached. A request without `temperature` is not cached, because the provider default is usually random. Failures are never cached.

Responses carry `x-gateway-cache: hit | miss | bypass`. On a hit, `x-gateway-provider` is `cache`.

## Example with fallback

```yaml
routes:
  smart:
    max_attempts: 2
    targets:
      - {provider: local-ollama, model: qwen3:4b-instruct-2507-q4_K_M}
      - {provider: backup-ollama, model: qwen3:4b-instruct-2507-q4_K_M}
```

The response carries `x-gateway-provider: <name>` showing which provider answered.

## Minimal example

```yaml
providers:
  local-ollama:
    type: ollama
    base_url: http://localhost:11434
routes:
  fast:
    provider: local-ollama
    model: qwen3:4b-instruct-2507-q4_K_M
```

## Startup errors

| Message | Fix |
|---------|-----|
| `config file not found` | Copy `gateway.example.yaml` to `gateway.yaml` |
| `route 'x' uses unknown provider 'y'` | Add `y` under `providers` or fix the name |
| `provider 'x' has unknown type` | Use a supported `type` |