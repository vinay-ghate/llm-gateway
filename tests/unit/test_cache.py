import pytest

from llm_gateway.cache.keys import is_cacheable, make_key
from llm_gateway.cache.memory import ResponseCache
from llm_gateway.schemas import ChatRequest, ChatResponse


def req(content="hi", **extra) -> ChatRequest:
    return ChatRequest(model="fast", messages=[{"role": "user", "content": content}], **extra)


def resp(text="ok") -> ChatResponse:
    return ChatResponse(choices=[{"message": {"role": "assistant", "content": text}}])


class Clock:
    def __init__(self) -> None:
        self.now = 0.0

    def __call__(self) -> float:
        return self.now


# --- keys ---
def test_same_request_same_key():
    assert make_key(req()) == make_key(req())


def test_different_messages_different_key():
    assert make_key(req("a")) != make_key(req("b"))


def test_different_params_different_key():
    assert make_key(req(temperature=0)) != make_key(req(temperature=0.5))


def test_stream_flag_does_not_change_key():
    assert make_key(req()) == make_key(req(stream=True))


def test_only_temperature_zero_is_cacheable_by_default():
    assert is_cacheable(req(temperature=0))
    assert not is_cacheable(req(temperature=0.7))
    assert not is_cacheable(req())  # unset means the provider default, which is random


def test_nonzero_temperature_cacheable_when_enabled():
    assert is_cacheable(req(temperature=0.7), allow_nonzero_temperature=True)
    assert is_cacheable(req(), allow_nonzero_temperature=True)


# --- store ---
def test_miss_then_hit():
    cache = ResponseCache(ttl_seconds=60, max_entries=10)
    assert cache.get("k") is None
    cache.put("k", resp("a"))
    assert cache.get("k").choices[0]["message"]["content"] == "a"


def test_entry_expires_after_ttl():
    clock = Clock()
    cache = ResponseCache(ttl_seconds=60, max_entries=10, clock=clock)
    cache.put("k", resp())
    clock.now = 59
    assert cache.get("k") is not None
    clock.now = 61
    assert cache.get("k") is None


def test_least_recently_used_entry_is_evicted():
    cache = ResponseCache(ttl_seconds=60, max_entries=2)
    cache.put("a", resp())
    cache.put("b", resp())
    cache.get("a")  # a is now most recent
    cache.put("c", resp())
    assert cache.get("b") is None
    assert cache.get("a") is not None
    assert cache.get("c") is not None


def test_returned_response_is_a_copy():
    cache = ResponseCache(ttl_seconds=60, max_entries=10)
    cache.put("k", resp("a"))
    cache.get("k").model = "mutated"
    assert cache.get("k").model is None


def test_invalid_sizes_are_rejected():
    with pytest.raises(ValueError):
        ResponseCache(ttl_seconds=0, max_entries=1)
    with pytest.raises(ValueError):
        ResponseCache(ttl_seconds=1, max_entries=0)
