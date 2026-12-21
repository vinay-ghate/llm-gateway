"""Turns provider config entries into provider objects.

To add a backend: write a `Provider` subclass and add it to `PROVIDER_TYPES`.
"""

from __future__ import annotations

from llm_gateway.config import GatewayConfig
from llm_gateway.errors import ConfigError
from llm_gateway.providers.base import Provider
from llm_gateway.providers.ollama import OllamaProvider

PROVIDER_TYPES: dict[str, type[Provider]] = {
    "ollama": OllamaProvider,
}


def build_providers(config: GatewayConfig) -> dict[str, Provider]:
    providers: dict[str, Provider] = {}
    for name, cfg in config.providers.items():
        provider_class = PROVIDER_TYPES.get(cfg.type)
        if provider_class is None:
            raise ConfigError(
                f"provider '{name}' has unknown type '{cfg.type}'. "
                f"Supported types: {sorted(PROVIDER_TYPES)}"
            )
        providers[name] = provider_class(
            name=name, base_url=cfg.base_url, timeout_seconds=cfg.timeout_seconds
        )
    return providers
