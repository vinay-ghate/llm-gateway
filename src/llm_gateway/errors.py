"""Gateway errors.

Every error carries an HTTP status and renders in the OpenAI error format, so
existing OpenAI clients can parse failures without special handling.
"""

from __future__ import annotations


class GatewayError(Exception):
    """Base class. Subclasses set the HTTP status and a machine-readable code."""

    status_code = 500
    code = "gateway_error"

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message

    @property
    def headers(self) -> dict[str, str]:
        """Extra HTTP headers to send with this error."""
        return {}

    def to_body(self) -> dict:
        return {"error": {"message": self.message, "type": self.code, "code": self.code}}


class ModelNotFoundError(GatewayError):
    status_code = 404
    code = "model_not_found"


class AuthenticationError(GatewayError):
    status_code = 401
    code = "invalid_api_key"


class RateLimitError(GatewayError):
    status_code = 429
    code = "rate_limit_exceeded"

    def __init__(self, message: str, retry_after: int) -> None:
        super().__init__(message)
        self.retry_after = retry_after

    @property
    def headers(self) -> dict[str, str]:
        return {"Retry-After": str(self.retry_after)}


class UnsupportedFeatureError(GatewayError):
    status_code = 400
    code = "unsupported_feature"


class ProviderError(GatewayError):
    """The upstream provider failed (unreachable, timed out, or returned an error)."""

    status_code = 502
    code = "provider_error"


class AllTargetsFailedError(ProviderError):
    """Every target of a route failed. The message lists each failure."""

    code = "all_targets_failed"


class ConfigError(Exception):
    """Invalid gateway configuration. Raised at startup, never during a request."""
