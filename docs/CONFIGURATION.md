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

Map of client-facing model name to target.

| Field | Required | Meaning |
|-------|----------|---------|
| `provider` | yes | Must match a key in `providers` |
| `model` | yes | Model name sent to that provider |

## Example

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