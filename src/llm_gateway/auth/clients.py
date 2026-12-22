"""Identify the calling client from its API key."""

from __future__ import annotations

import hashlib
import hmac
from collections.abc import Mapping
from dataclasses import dataclass

from llm_gateway.config import GatewayConfig, Limits
from llm_gateway.errors import AuthenticationError, ConfigError


@dataclass(frozen=True)
class Client:
    name: str
    limits: Limits


ANONYMOUS = Client("anonymous", Limits())


def _digest(key: str) -> str:
    return hashlib.sha256(key.encode()).hexdigest()


class Authenticator:
    """Maps `Authorization: Bearer <key>` to a client.

    Keys are stored as SHA-256 digests and compared in constant time.
    With no clients configured, authentication is off and every caller is `anonymous`.
    """

    def __init__(self, clients_by_digest: dict[str, Client], anonymous: Client = ANONYMOUS) -> None:
        self._by_digest = clients_by_digest
        self._anonymous = anonymous

    def authenticate(self, authorization: str | None) -> Client:
        if not self._by_digest:
            return self._anonymous
        scheme, _, token = (authorization or "").partition(" ")
        if scheme.lower() != "bearer" or not token.strip():
            raise AuthenticationError("missing API key. Send 'Authorization: Bearer <key>'")
        candidate = _digest(token.strip())
        for digest, client in self._by_digest.items():
            if hmac.compare_digest(candidate, digest):
                return client
        raise AuthenticationError("invalid API key")


def build_authenticator(config: GatewayConfig, environ: Mapping[str, str]) -> Authenticator:
    by_digest: dict[str, Client] = {}
    for name, cfg in config.clients.items():
        key = environ.get(cfg.api_key_env)
        if not key:
            raise ConfigError(
                f"client '{name}' needs environment variable {cfg.api_key_env}, which is not set"
            )
        digest = _digest(key)
        if digest in by_digest:
            raise ConfigError(
                f"client '{name}' uses the same API key as '{by_digest[digest].name}'"
            )
        by_digest[digest] = Client(name, Limits(**cfg.model_dump(exclude={"api_key_env"})))
    return Authenticator(by_digest, Client("anonymous", config.default_limits))
