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

## `clients` and `default_limits`

API keys and per-minute limits.

```yaml
clients:
  alice:
    api_key_env: GATEWAY_KEY_ALICE   # name of an environment variable holding the key
    requests_per_minute: 60
    tokens_per_minute: 20000
default_limits:                       # used when no clients are configured
  requests_per_minute: 120
```

| Field | Default | Meaning |
|-------|---------|---------|
| `clients.<name>.api_key_env` | required | Environment variable that holds this client's key. The key never goes in the file |
| `requests_per_minute` | unlimited | Exact sliding-window limit |
| `tokens_per_minute` | unlimited | Soft limit, see below |
| `default_limits` | unlimited | Limits for anonymous callers |

- With no `clients`, authentication is off and every caller is `anonymous`.
- With `clients`, `/v1/*` needs `Authorization: Bearer <key>`. Missing or wrong keys get 401. `/health` stays open.
- A missing environment variable, or two clients with the same key, stops startup.
- Over the limit returns 429 with a `Retry-After` header (seconds).
- Token usage is only known after the provider answers. A request is refused once tokens used in the last minute reach the limit, so one request can overshoot it. Cache hits use no tokens but still count as requests.

## `prices` and `admin`

```yaml
prices:                      # USD per 1,000 tokens, keyed by route alias
  smart: {prompt_per_1k: 0.0005, completion_per_1k: 0.0015}
admin:
  api_key_env: GATEWAY_ADMIN_KEY   # enables GET /admin/usage
```

- A route without a price costs 0 (local models).
- A price for a name that is not a route stops startup.
- Cost = prompt tokens / 1000 x `prompt_per_1k` + completion tokens / 1000 x `completion_per_1k`, from the `usage` the provider returns.
- `GET /admin/usage` with `Authorization: Bearer <admin key>` returns totals per client and model: requests, cache hits, tokens, `cost_usd`. Without `admin` configured the endpoint does not exist.
- Usage is held in memory and resets on restart. Persistent storage is on the roadmap.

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