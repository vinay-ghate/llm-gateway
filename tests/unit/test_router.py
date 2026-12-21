import pytest

from llm_gateway.errors import ModelNotFoundError
from llm_gateway.routing.router import Router
from tests.conftest import FakeProvider


def test_resolves_alias_to_provider_and_upstream_model(config):
    provider = FakeProvider("p1")
    (target,) = Router(config.routes, {"p1": provider}).resolve("fast")
    assert target.provider is provider
    assert target.upstream_model == "real-model"


def test_unknown_model_lists_available_ones(config):
    router = Router(config.routes, {"p1": FakeProvider("p1")})
    with pytest.raises(ModelNotFoundError, match="fast"):
        router.resolve("gpt-9")


def test_models_are_sorted(config):
    assert Router(config.routes, {"p1": FakeProvider("p1")}).models() == ["fast"]


def test_route_with_several_targets_keeps_order():
    from llm_gateway.config import GatewayConfig

    cfg = GatewayConfig.model_validate(
        {
            "providers": {
                "a": {"type": "ollama", "base_url": "x"},
                "b": {"type": "ollama", "base_url": "x"},
            },
            "routes": {
                "r": {
                    "targets": [{"provider": "b", "model": "mb"}, {"provider": "a", "model": "ma"}]
                }
            },
        }
    )
    pa, pb = FakeProvider("a"), FakeProvider("b")
    targets = Router(cfg.routes, {"a": pa, "b": pb}).resolve("r")
    assert [t.provider for t in targets] == [pb, pa]
