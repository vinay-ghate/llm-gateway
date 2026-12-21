"""Gateway configuration: a YAML file validated into typed objects.

Validation happens once at startup. A bad file stops the gateway immediately
with a clear message instead of failing on the first request.
"""

from __future__ import annotations

import os
from pathlib import Path

import yaml
from pydantic import BaseModel, ConfigDict, ValidationError

from llm_gateway.errors import ConfigError

DEFAULT_CONFIG_PATH = "gateway.yaml"
CONFIG_ENV_VAR = "GATEWAY_CONFIG"


class ProviderConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: str
    base_url: str
    timeout_seconds: float = 120.0


class RouteConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    provider: str
    model: str


class GatewayConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    providers: dict[str, ProviderConfig]
    routes: dict[str, RouteConfig]

    def check_references(self) -> None:
        """Every route must point at a provider that exists."""
        for alias, route in self.routes.items():
            if route.provider not in self.providers:
                raise ConfigError(
                    f"route '{alias}' uses unknown provider '{route.provider}'. "
                    f"Known providers: {sorted(self.providers)}"
                )


def load_config(path: str | os.PathLike | None = None) -> GatewayConfig:
    """Load config from `path`, else $GATEWAY_CONFIG, else ./gateway.yaml."""
    config_path = Path(path or os.environ.get(CONFIG_ENV_VAR) or DEFAULT_CONFIG_PATH)
    try:
        raw = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise ConfigError(
            f"config file not found: {config_path}. "
            "Copy gateway.example.yaml to gateway.yaml."
        ) from exc
    except yaml.YAMLError as exc:
        raise ConfigError(f"{config_path} is not valid YAML: {exc}") from exc

    try:
        config = GatewayConfig.model_validate(raw or {})
    except ValidationError as exc:
        raise ConfigError(f"invalid config in {config_path}:\n{exc}") from exc

    config.check_references()
    return config
