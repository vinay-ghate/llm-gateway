# Contributing

## Setup

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
```

## Workflow

1. Pick a story from [docs/ROADMAP.md](docs/ROADMAP.md) and check it is in the current sprint file.
2. Branch: `git switch -c feat/<short-name>`.
3. Write the failing test first, then the smallest implementation.
4. Run `python -m ruff format .`, `python -m ruff check .` and `python -m pytest -m "not live"`.
5. Update docs. Tick the story in the sprint file.
6. Commit with Conventional Commits (`feat:`, `fix:`, `test:`, `docs:`, `chore:`, `refactor:`) and open a pull request.

## Conventions

See [.kiro/steering/structure.md](.kiro/steering/structure.md). In short: one concern per module, providers know nothing about routing, errors are `GatewayError` subclasses, secrets come from environment variables.

## Adding things

- New backend: follow [.kiro/skills/add-provider/SKILL.md](.kiro/skills/add-provider/SKILL.md).
- New capability: follow [.kiro/skills/add-feature-module/SKILL.md](.kiro/skills/add-feature-module/SKILL.md).
- Hard-to-reverse decision: write an ADR from [docs/adr/0000-template.md](docs/adr/0000-template.md).

## Kiro agents

`gateway-dev` implements stories and `gateway-reviewer` reviews changes. Both load the steering files.