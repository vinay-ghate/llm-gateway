# Sprint 5: Cost tracking

- **Goal**: an operator can see what each client spent on each model.

## Stories

- [x] S6.1 Price table in config
- [x] S6.2 Usage and cost recorded per client and model
- [x] S6.3 `/admin/usage` endpoint, behind an admin key

## Retrospective

- Went well: the pipeline in `service.py` took cost recording as a few lines.
- Change next time: the ledger is in memory. SQLite persistence and Prometheus metrics are the next candidates (E7).

## Carry-over

None.