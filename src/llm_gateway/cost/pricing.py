"""Turns token usage into money using the price table from config."""

from __future__ import annotations

from llm_gateway.config import PriceConfig
from llm_gateway.schemas import Usage


class PriceTable:
    """Prices are per 1,000 tokens, keyed by the model name clients use."""

    def __init__(self, prices: dict[str, PriceConfig]) -> None:
        self._prices = prices

    def cost(self, model: str, usage: Usage | None) -> float:
        """Cost in USD. Models without a price (for example local ones) cost 0."""
        price = self._prices.get(model)
        if price is None or usage is None:
            return 0.0
        return (
            usage.prompt_tokens / 1000 * price.prompt_per_1k
            + usage.completion_tokens / 1000 * price.completion_per_1k
        )
