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