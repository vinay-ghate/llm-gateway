"""Model routing: which targets serve a requested model name, in priority order."""

from __future__ import annotations

from dataclasses import dataclass

from llm_gateway.config import RouteConfig
from llm_gateway.errors import ModelNotFoundError
from llm_gateway.providers.base import Provider


@dataclass(frozen=True)
class Target:
    """One provider plus the model name to send it."""

    provider: Provider
    upstream_model: str


class Router:
    def __init__(self, routes: dict[str, RouteConfig], providers: dict[str, Provider]) -> None:
        self._routes = routes
        self._providers = providers

    def resolve(self, model: str) -> list[Target]:
        """Return the ordered targets for `model`. The first is preferred."""
        route = self._routes.get(model)
        if route is None:
            raise ModelNotFoundError(
                f"model '{model}' is not configured. Available: {self.models()}"
            )
        return [Target(self._providers[t.provider], t.model) for t in route.targets]

    def max_attempts(self, model: str) -> int:
        return self._routes[model].max_attempts

    def models(self) -> list[str]:
        return sorted(self._routes)
