---
name: add-feature-module
description: Add a gateway capability such as fallback, caching, rate limiting or cost tracking as an isolated, tested module. Use when implementing a roadmap story.
---

# Add a feature module

1. Find the story in `docs/ROADMAP.md`. If it is not in the current `docs/sprints/sprint-NN.md`, add it there first.
2. Restate the acceptance criteria as test names. Write those tests first in `tests/unit/`.
3. Create a package `src/llm_gateway/<feature>/` with:
   - a small interface or class with one clear responsibility,
   - no imports from `api/` and none from other feature packages,
   - an in-memory implementation first. Persistence (SQLite, Redis) is a separate story behind the same interface.
4. Add config fields to `config.py` with safe defaults so existing `gateway.yaml` files keep working. Feature off by default unless the story says otherwise.
5. Wire it into `service.py` (the pipeline) in as few lines as possible. `api/app.py` only maps results to HTTP headers and errors.
6. Update `docs/ARCHITECTURE.md` (request flow) and `docs/CONFIGURATION.md`.
7. If the choice was non-obvious (storage, algorithm), write an ADR.
8. Tick the story in the sprint file. Run ruff and pytest. Commit with `feat(<feature>): ...`.
