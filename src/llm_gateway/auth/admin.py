"""Admin access: one shared key, read from the environment."""

from __future__ import annotations

import hmac
from collections.abc import Callable, Mapping

from llm_gateway.config import AdminConfig
from llm_gateway.errors import AuthenticationError, ConfigError


def build_admin_check(
    config: AdminConfig, environ: Mapping[str, str]
) -> Callable[[str | None], None]:
    """Return a function that raises `AuthenticationError` unless the admin key is given."""
    key = environ.get(config.api_key_env)
    if not key:
        raise ConfigError(
            f"admin needs environment variable {config.api_key_env}, which is not set"
        )

    def check(authorization: str | None) -> None:
        scheme, _, token = (authorization or "").partition(" ")
        if scheme.lower() != "bearer" or not hmac.compare_digest(token.strip(), key):
            raise AuthenticationError("invalid admin key")

    return check
