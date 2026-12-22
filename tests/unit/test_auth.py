import pytest

from llm_gateway.auth.clients import Authenticator, build_authenticator
from llm_gateway.config import GatewayConfig, Limits
from llm_gateway.errors import AuthenticationError, ConfigError

BASE = {
    "providers": {"p": {"type": "ollama", "base_url": "x"}},
    "routes": {"fast": {"provider": "p", "model": "m"}},
}


def make(clients=None, default_limits=None) -> GatewayConfig:
    raw = {**BASE}
    if clients:
        raw["clients"] = clients
    if default_limits:
        raw["default_limits"] = default_limits
    return GatewayConfig.model_validate(raw)


def test_without_clients_everyone_is_anonymous_with_default_limits():
    auth = build_authenticator(make(default_limits={"requests_per_minute": 5}), {})
    client = auth.authenticate(None)
    assert client.name == "anonymous"
    assert client.limits == Limits(requests_per_minute=5)


def test_valid_key_identifies_client_and_applies_its_limits():
    config = make({"alice": {"api_key_env": "KEY_A", "requests_per_minute": 3}})
    auth = build_authenticator(config, {"KEY_A": "secret-a"})
    client = auth.authenticate("Bearer secret-a")
    assert client.name == "alice"
    assert client.limits.requests_per_minute == 3


@pytest.mark.parametrize("header", [None, "", "Bearer wrong", "secret-a", "Basic secret-a"])
def test_missing_or_wrong_key_is_rejected_when_clients_exist(header):
    config = make({"alice": {"api_key_env": "KEY_A"}})
    auth = build_authenticator(config, {"KEY_A": "secret-a"})
    with pytest.raises(AuthenticationError) as exc:
        auth.authenticate(header)
    assert exc.value.status_code == 401


def test_missing_env_var_fails_at_startup():
    config = make({"alice": {"api_key_env": "KEY_A"}})
    with pytest.raises(ConfigError, match="KEY_A"):
        build_authenticator(config, {})


def test_duplicate_keys_are_rejected():
    config = make({"a": {"api_key_env": "K1"}, "b": {"api_key_env": "K2"}})
    with pytest.raises(ConfigError, match="same API key"):
        build_authenticator(config, {"K1": "x", "K2": "x"})


def test_authenticator_type_is_exposed():
    assert isinstance(build_authenticator(make(), {}), Authenticator)


def test_admin_key_missing_from_environment_fails_at_startup():
    from llm_gateway.auth.admin import build_admin_check
    from llm_gateway.config import AdminConfig

    with pytest.raises(ConfigError, match="ADMIN"):
        build_admin_check(AdminConfig(api_key_env="ADMIN"), {})
