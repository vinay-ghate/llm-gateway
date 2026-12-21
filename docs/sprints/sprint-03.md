# Sprint 3: Caching

- **Goal**: an identical deterministic request is answered from memory without calling a provider.

## Stories

- [x] S4.1 In-memory exact-match cache keyed on model, messages and parameters
- [x] S4.2 TTL and max size from config
- [x] S4.3 `x-gateway-cache` header
- [x] S4.4 Skip non-deterministic requests unless enabled

## Demo

```powershell
curl -i http://127.0.0.1:8000/v1/chat/completions -H "Content-Type: application/json" `
  -d '{\"model\":\"fast\",\"temperature\":0,\"messages\":[{\"role\":\"user\",\"content\":\"say pong\"}]}'
```

Run it twice. The second response has `x-gateway-cache: hit`.

## Retrospective

- Went well: an injectable clock made TTL tests instant and free of sleeps.
- Change next time: extracted `service.py` so features plug into one pipeline instead of growing `app.py`. The cache is per process; a shared store (Redis or SQLite) is a later story.

## Carry-over

None.