from __future__ import annotations

from backend.eval.release_metrics import CostRates, estimate_request_cost_usd, estimate_tokens, percentile


def test_percentile_basic() -> None:
    values = [1.0, 2.0, 3.0, 4.0]
    assert percentile(values, 50) == 2.5
    assert percentile(values, 95) >= 3.0


def test_estimate_tokens_non_empty() -> None:
    assert estimate_tokens("abcd") == 1
    assert estimate_tokens("abcdefgh") == 2


def test_estimate_request_cost() -> None:
    rates = CostRates(input_per_1k_tokens=0.001, output_per_1k_tokens=0.002)
    cost = estimate_request_cost_usd(1000, 500, rates)
    assert cost == 0.002
