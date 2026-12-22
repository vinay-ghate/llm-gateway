# Sprint 4: API keys and rate limits

- **Goal**: each client has its own key and cannot exceed its request or token budget.

## Stories

- [x] S5.1 API-key client identification
- [x] S5.2 Requests-per-minute limit, 429 with `Retry-After`
- [x] S5.3 Tokens-per-minute limit

## Retrospective

- Went well: limiter and authenticator take an injectable clock and environment, so tests need no sleeps or real env vars.
- Change next time: limits are per process and in memory. Shared state (Redis) is a later story. The token limit is soft by design.

## Carry-over

None.