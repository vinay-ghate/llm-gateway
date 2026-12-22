import pytest

from llm_gateway.config import PriceConfig
from llm_gateway.cost.pricing import PriceTable
from llm_gateway.cost.tracker import UsageTracker
from llm_gateway.schemas import Usage


def test_cost_is_tokens_times_price_per_1k():
    table = PriceTable({"fast": PriceConfig(prompt_per_1k=0.5, completion_per_1k=1.5)})
    usage = Usage(prompt_tokens=2000, completion_tokens=1000, total_tokens=3000)
    assert table.cost("fast", usage) == pytest.approx(1.0 + 1.5)


def test_model_without_price_is_free():
    assert PriceTable({}).cost("fast", Usage(prompt_tokens=10, completion_tokens=10)) == 0.0


def test_missing_usage_costs_nothing():
    table = PriceTable({"fast": PriceConfig(prompt_per_1k=1, completion_per_1k=1)})
    assert table.cost("fast", None) == 0.0


def test_tracker_sums_per_client_and_model():
    tracker = UsageTracker()
    tracker.record(
        "alice", "fast", Usage(prompt_tokens=10, completion_tokens=5, total_tokens=15), 0.01
    )
    tracker.record(
        "alice", "fast", Usage(prompt_tokens=20, completion_tokens=5, total_tokens=25), 0.02
    )
    tracker.record("bob", "fast", Usage(prompt_tokens=1, completion_tokens=1, total_tokens=2), 0.0)
    rows = {(r["client"], r["model"]): r for r in tracker.summary()}
    alice = rows[("alice", "fast")]
    assert alice["requests"] == 2
    assert alice["prompt_tokens"] == 30
    assert alice["completion_tokens"] == 10
    assert alice["total_tokens"] == 40
    assert alice["cost_usd"] == pytest.approx(0.03)
    assert rows[("bob", "fast")]["requests"] == 1


def test_cache_hits_are_counted_but_cost_nothing():
    tracker = UsageTracker()
    tracker.record("alice", "fast", Usage(total_tokens=15), 0.5)
    tracker.record_cache_hit("alice", "fast")
    (row,) = tracker.summary()
    assert row["requests"] == 2
    assert row["cache_hits"] == 1
    assert row["total_tokens"] == 15
    assert row["cost_usd"] == 0.5


def test_summary_is_sorted_and_total_available():
    tracker = UsageTracker()
    tracker.record("b", "fast", Usage(total_tokens=1), 1.0)
    tracker.record("a", "fast", Usage(total_tokens=1), 2.0)
    assert [r["client"] for r in tracker.summary()] == ["a", "b"]
    assert tracker.total_cost() == pytest.approx(3.0)
