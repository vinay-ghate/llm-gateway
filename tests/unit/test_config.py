import pytest

from llm_gateway.config import load_config
from llm_gateway.errors import ConfigError

VALID = """
providers:
  p1: {type: ollama, base_url: "http://localhost:11434"}
routes:
  fast: {provider: p1, model: m}
"""


def test_loads_valid_file(tmp_path):
    path = tmp_path / "g.yaml"
    path.write_text(VALID)
    config = load_config(path)
    assert config.routes["fast"].targets[0].model == "m"
    assert config.providers["p1"].timeout_seconds == 120.0


def test_reads_path_from_env(tmp_path, monkeypatch):
    path = tmp_path / "env.yaml"
    path.write_text(VALID)
    monkeypatch.setenv("GATEWAY_CONFIG", str(path))
    assert "fast" in load_config().routes


def test_missing_file_gives_helpful_error(tmp_path):
    with pytest.raises(ConfigError, match="gateway.example.yaml"):
        load_config(tmp_path / "nope.yaml")


def test_route_with_unknown_provider_is_rejected(tmp_path):
    path = tmp_path / "g.yaml"
    path.write_text(VALID.replace("provider: p1", "provider: ghost"))
    with pytest.raises(ConfigError, match="unknown provider 'ghost'"):
        load_config(path)


def test_unknown_field_is_rejected(tmp_path):
    path = tmp_path / "g.yaml"
    path.write_text(VALID + "typo_section: {}\n")
    with pytest.raises(ConfigError):
        load_config(path)


def test_route_accepts_ordered_targets(tmp_path):
    path = tmp_path / "g.yaml"
    path.write_text(
        """
providers:
  p1: {type: ollama, base_url: "http://x"}
  p2: {type: ollama, base_url: "http://y"}
routes:
  fast:
    max_attempts: 2
    targets:
      - {provider: p1, model: a}
      - {provider: p2, model: b}
"""
    )
    route = load_config(path).routes["fast"]
    assert [t.model for t in route.targets] == ["a", "b"]
    assert route.max_attempts == 2


def test_shorthand_route_becomes_single_target(tmp_path):
    path = tmp_path / "g.yaml"
    path.write_text(VALID)
    assert len(load_config(path).routes["fast"].targets) == 1


def test_route_mixing_shorthand_and_targets_is_rejected(tmp_path):
    path = tmp_path / "g.yaml"
    path.write_text(
        VALID.replace(
            "{provider: p1, model: m}",
            "{provider: p1, model: m, targets: [{provider: p1, model: m}]}",
        )
    )
    with pytest.raises(ConfigError, match="not both"):
        load_config(path)


def test_route_without_targets_is_rejected(tmp_path):
    path = tmp_path / "g.yaml"
    path.write_text(VALID.replace("{provider: p1, model: m}", "{}"))
    with pytest.raises(ConfigError, match="at least one target"):
        load_config(path)


def test_target_with_unknown_provider_is_rejected(tmp_path):
    path = tmp_path / "g.yaml"
    path.write_text(
        VALID.replace("{provider: p1, model: m}", "{targets: [{provider: ghost, model: m}]}")
    )
    with pytest.raises(ConfigError, match="ghost"):
        load_config(path)


def test_cache_is_off_by_default(tmp_path):
    path = tmp_path / "g.yaml"
    path.write_text(VALID)
    cache = load_config(path).cache
    assert cache.enabled is False
    assert cache.ttl_seconds == 300


def test_cache_settings_are_validated(tmp_path):
    path = tmp_path / "g.yaml"
    path.write_text(VALID + "cache: {enabled: true, ttl_seconds: 0}\n")
    with pytest.raises(ConfigError):
        load_config(path)


def test_price_for_unknown_route_is_rejected(tmp_path):
    path = tmp_path / "g.yaml"
    path.write_text(VALID + "prices: {ghost: {prompt_per_1k: 1}}\n")
    with pytest.raises(ConfigError, match="ghost"):
        load_config(path)


def test_negative_price_is_rejected(tmp_path):
    path = tmp_path / "g.yaml"
    path.write_text(VALID + "prices: {fast: {prompt_per_1k: -1}}\n")
    with pytest.raises(ConfigError):
        load_config(path)
