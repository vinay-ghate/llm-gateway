# Sprint 1: Walking skeleton with routing

- **Goal**: `POST /v1/chat/completions` with `"model": "fast"` returns an answer from local Ollama.

## Stories

- [x] S1.2 Typed YAML config validated at startup
- [x] S1.3 Provider contract and Ollama provider
- [x] S1.4 OpenAI-compatible endpoints
- [x] S2.1 Route alias to provider and upstream model
- [x] S2.2 Unknown model returns 404

## Demo

```powershell
Copy-Item gateway.example.yaml gateway.yaml
llm-gateway
curl http://127.0.0.1:8000/v1/chat/completions -H "Content-Type: application/json" `
  -d '{\"model\":\"fast\",\"messages\":[{\"role\":\"user\",\"content\":\"say pong\"}]}'
```

## Test status

20 tests pass, including one live test against `qwen3:4b-instruct-2507-q4_K_M`.

## Retrospective

- Went well: injecting providers into `create_app` made API tests simple and network-free.
- Change next time: streaming was rejected with a 400 here; schedule it explicitly.

## Carry-over

None. Streaming is in E7.