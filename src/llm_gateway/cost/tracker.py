"""In-memory usage ledger, grouped by client and model."""

from __future__ import annotations

from dataclasses import dataclass

from llm_gateway.schemas import Usage


@dataclass
class _Totals:
    requests: int = 0
    cache_hits: int = 0
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    cost_usd: float = 0.0


class UsageTracker:
    def __init__(self) -> None:
        self._totals: dict[tuple[str, str], _Totals] = {}

    def _row(self, client: str, model: str) -> _Totals:
        return self._totals.setdefault((client, model), _Totals())

    def record(self, client: str, model: str, usage: Usage | None, cost_usd: float) -> None:
        row = self._row(client, model)
        row.requests += 1
        row.cost_usd += cost_usd
        if usage is not None:
            row.prompt_tokens += usage.prompt_tokens
            row.completion_tokens += usage.completion_tokens
            row.total_tokens += usage.total_tokens

    def record_cache_hit(self, client: str, model: str) -> None:
        """A request answered from cache: counted, but no tokens and no cost."""
        row = self._row(client, model)
        row.requests += 1
        row.cache_hits += 1

    def summary(self) -> list[dict]:
        return [
            {
                "client": client,
                "model": model,
                **{**vars(totals), "cost_usd": round(totals.cost_usd, 6)},
            }
            for (client, model), totals in sorted(self._totals.items())
        ]

    def total_cost(self) -> float:
        return sum(t.cost_usd for t in self._totals.values())
