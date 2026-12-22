"""Gateway configuration: a YAML file validated into typed objects.

Validation happens once at startup. A bad file stops the gateway immediately
with a clear message instead of failing on the first request.
"""

from __future__ import annotations

import os
from pathlib import Path

import yaml
from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

from llm_gateway.errors import ConfigError

DEFAULT_CONFIG_PATH = "gateway.yaml"
CONFIG_ENV_VAR = "GATEWAY_CONFIG"


class ProviderConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: str
    base_url: str
    timeout_seconds: float = 120.0


class TargetConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    provider: str
    model: str


class RouteConfig(BaseModel):
    """A route has ordered `targets`. `provider` + `model` is shorthand for one target."""

    model_config = ConfigDict(extra="forbid")

    targets: list[TargetConfig] = Field(default_factory=list)
    provider: str | None = None
    model: str | None = None
    max_attempts: int = Field(default=1, ge=1)  # tries per target before falling back

    @model_validator(mode="after")
    def _normalize(self) -> RouteConfig:
        if self.provider or self.model:
            if self.targets:
                raise ValueError("use either provider/model or targets, not both")
            if not (self.provider and self.model):
                raise ValueError("provider and model must be set together")
            self.targets = [TargetConfig(provider=self.provider, model=self.model)]
            self.provider = self.model = None
        if not self.targets:
            raise ValueError("a route needs at least one target")
        return self


class Limits(BaseModel):
    """Per-minute caps. `None` means unlimited."""

    model_config = ConfigDict(extra="forbid")

    requests_per_minute: int | None = Field(default=None, ge=1)
    tokens_per_minute: int | None = Field(default=None, ge=1)


class ClientConfig(Limits):
    """A client that may call the gateway. The key itself is read from the environment."""

    api_key_env: str


class PriceConfig(BaseModel):
    """USD per 1,000 tokens."""

    model_config = ConfigDict(extra="forbid")

    prompt_per_1k: float = Field(default=0.0, ge=0)
    completion_per_1k: float = Field(default=0.0, ge=0)


class AdminConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    api_key_env: str


class CacheConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    enabled: bool = False
    ttl_seconds: float = Field(default=300.0, gt=0)
    max_entries: int = Field(default=1000, ge=1)
    # Default: cache only requests with temperature == 0 (deterministic).
    cache_nonzero_temperature: bool = False


class GatewayConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    providers: dict[str, ProviderConfig]
    routes: dict[str, RouteConfig]
    cache: CacheConfig = Field(default_factory=CacheConfig)
    # With no clients, auth is off and everyone shares `default_limits`.
    clients: dict[str, ClientConfig] = Field(default_factory=dict)
    default_limits: Limits = Field(default_factory=Limits)
    # Keyed by route alias (the model name clients send). Unlisted models cost 0.
    prices: dict[str, PriceConfig] = Field(default_factory=dict)
    # Enables GET /admin/usage. Without it the endpoint does not exist.
    admin: AdminConfig | None = None

    def check_references(self) -> None:
        """Routes must use known providers, and prices must name known routes."""
        for alias in self.prices:
            if alias not in self.routes:
                raise ConfigError(
                    f"price entry '{alias}' matches no route. Known routes: {sorted(self.routes)}"
                )
        for alias, route in self.routes.items():
            for target in route.targets:
                if target.provider not in self.providers:
                    raise ConfigError(
                        f"route '{alias}' uses unknown provider '{target.provider}'. "
                        f"Known providers: {sorted(self.providers)}"
                    )


def load_config(path: str | os.PathLike | None = None) -> GatewayConfig:
    """Load config from `path`, else $GATEWAY_CONFIG, else ./gateway.yaml."""
    config_path = Path(path or os.environ.get(CONFIG_ENV_VAR) or DEFAULT_CONFIG_PATH)
    try:
        raw = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise ConfigError(
            f"config file not found: {config_path}. Copy gateway.example.yaml to gateway.yaml."
        ) from exc
    except yaml.YAMLError as exc:
        raise ConfigError(f"{config_path} is not valid YAML: {exc}") from exc

    try:
        config = GatewayConfig.model_validate(raw or {})
    except ValidationError as exc:
        raise ConfigError(f"invalid config in {config_path}:\n{exc}") from exc

    config.check_references()
    return config
