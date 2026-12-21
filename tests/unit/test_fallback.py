import pytest

from llm_gateway.errors import AllTargetsFailedError
from llm_gateway.routing.fallback import call_with_fallback
from llm_gateway.routing.router import Target
from llm_gateway.schemas import ChatRequest
from tests.conftest import FakeProvider

REQUEST = ChatRequest(model="fast", messages=[{"role": "user", "content": "hi"}])


async def test_first_healthy_target_is_used():
    a, b = FakeProvider("a"), FakeProvider("b")
    result = await call_with_fallback([Target(a, "ma"), Target(b, "mb")], REQUEST)
    assert result.target.provider is a
    assert b.calls == []


async def test_falls_back_to_next_target_when_first_fails():
    a, b = FakeProvider("a", fail=True), FakeProvider("b")
    result = await call_with_fallback([Target(a, "ma"), Target(b, "mb")], REQUEST)
    assert result.target.provider is b
    assert result.response.choices[0]["message"]["content"] == "hi"
    assert b.calls[0][1] == "mb"


async def test_all_failing_reports_every_failure():
    a, b = FakeProvider("a", fail=True), FakeProvider("b", fail=True)
    with pytest.raises(AllTargetsFailedError) as exc:
        await call_with_fallback([Target(a, "ma"), Target(b, "mb")], REQUEST)
    assert "'a'" in exc.value.message and "'b'" in exc.value.message
    assert exc.value.status_code == 502


async def test_retries_same_target_before_moving_on():
    a = FakeProvider("a", fail_times=2)
    result = await call_with_fallback([Target(a, "ma")], REQUEST, max_attempts=3)
    assert result.target.provider is a
    assert len(a.calls) == 3


async def test_gives_up_on_target_after_max_attempts():
    a, b = FakeProvider("a", fail=True), FakeProvider("b")
    await call_with_fallback([Target(a, "ma"), Target(b, "mb")], REQUEST, max_attempts=2)
    assert len(a.calls) == 2
    assert len(b.calls) == 1


async def test_non_provider_errors_are_not_swallowed():
    class Broken(FakeProvider):
        async def chat(self, request, upstream_model):
            raise KeyError("bug")

    with pytest.raises(KeyError):
        await call_with_fallback(
            [Target(Broken("a"), "m"), Target(FakeProvider("b"), "m")], REQUEST
        )
