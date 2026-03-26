from __future__ import annotations

from backend.retrieval.metrics import ndcg_at_k, recall_at_k


def test_recall_at_k() -> None:
    predictions = [["a", "b", "c"], ["x", "y", "z"]]
    gold = [{"c"}, {"q"}]
    score = recall_at_k(predictions, gold, 3)
    assert score == 0.5


def test_ndcg_at_k_reasonable_value() -> None:
    predictions = [["a", "b", "c"], ["x", "y", "z"]]
    gold_ranked = [["a", "x"], ["y", "x"]]
    score = ndcg_at_k(predictions, gold_ranked, 3)
    assert 0.0 <= score <= 1.0
