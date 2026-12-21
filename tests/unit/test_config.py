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
    assert config.routes["fast"].model == "m"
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
