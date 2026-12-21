---
inclusion: always
---

# Agile workflow

Work in short sprints. Each sprint delivers a working, tested slice.

1. **Backlog**: `docs/ROADMAP.md` lists epics and user stories with acceptance criteria.
2. **Sprint plan**: copy `docs/sprints/TEMPLATE.md` to `docs/sprints/sprint-NN.md`. Pick stories, state the goal.
3. **Story loop** (repeat per story):
   1. Write the failing test that encodes the acceptance criteria.
   2. Implement the smallest change that passes.
   3. Run `ruff check .` and `pytest -m "not live"`.
   4. Update docs touched by the change (README, architecture, config reference).
   5. Commit with a Conventional Commit message (`feat:`, `fix:`, `test:`, `docs:`, `chore:`, `refactor:`).
4. **Definition of done**: tests pass, lint clean, docs updated, story ticked in the sprint file, no secrets committed.
5. **Review**: record what went well and what to change in the sprint file. Move unfinished stories back to the backlog.

Design decisions that are hard to reverse get an ADR in `docs/adr/` (copy `0000-template.md`).

Branches: `main` is always green. Work on `feat/<short-name>` branches and merge through pull requests.
