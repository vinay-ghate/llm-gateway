# Sprint 2: Fallback

- **Goal**: when the preferred provider fails, the client still gets an answer from the next target.

## Stories

- [x] S3.1 Ordered targets with fallback
- [x] S3.2 Retries per target (`max_attempts`)
- [x] S3.3 `x-gateway-provider` response header

## Demo

Configure a route whose first target points at a dead port. The request succeeds and `x-gateway-provider` names the second provider. Covered by `tests/unit/test_api.py::test_fallback_serves_from_second_target_and_reports_it`.

## Retrospective

- Went well: `call_with_fallback` is a pure function over a list of targets, so it is tested without HTTP.
- Change next time: no backoff delay between retries yet. Add one with an injectable clock if providers need it.

## Carry-over

None.