"""Model routing: which provider and upstream model serve a requested name."""

from __future__ import annotations

from dataclasses import dataclass

from llm_gateway.config import RouteConfig
from llm_gateway.errors import ModelNotFoundError
from llm_gateway.providers.base import Provider


@dataclass(frozen=True)
class Target:
    """A resolved destination for one request."""

    provider: Provider
    upstream_model: str


class Router:
    def __init__(self, routes: dict[str, RouteConfig], providers: dict[str, Provider]) -> None:
        self._routes = routes
        self._providers = providers

    def resolve(self, model: str) -> Target:
        route = self._routes.get(model)
        if route is None:
            raise ModelNotFoundError(
                f"model '{model}' is not configured. Available: {self.models()}"
            )
        return Target(provider=self._providers[route.provider], upstream_model=route.model)

    def models(self) -> list[str]:
        return sorted(self._routes)
