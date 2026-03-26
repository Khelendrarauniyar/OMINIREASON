from __future__ import annotations

from backend.rerank.service import is_low_signal_passage, rerank_candidates


def test_rerank_candidates_orders_by_overlap() -> None:
    query = "what causes evaporation at liquid surface"
    candidates = [
        {"chunk_id": "c3", "text": "photosynthesis is a plant process"},
        {"chunk_id": "c1", "text": "evaporation happens at liquid surface"},
        {"chunk_id": "c2", "text": "wind affects evaporation"},
    ]

    ranked = rerank_candidates(query, candidates, top_n=3)

    assert ranked[0].chunk_id == "c1"
    assert ranked[0].score >= ranked[1].score


def test_rerank_filters_duplicates_and_low_signal() -> None:
    query = "evaporation liquid surface"
    candidates = [
        {"chunk_id": "a", "text": "evaporation happens at liquid surface"},
        {"chunk_id": "b", "text": "evaporation happens at liquid surface"},
        {"chunk_id": "c", "text": "short"},
        {"chunk_id": "d", "text": "wind affects evaporation at surface"},
    ]

    ranked = rerank_candidates(query, candidates, top_n=10, min_score=0.2)
    ids = [r.chunk_id for r in ranked]

    assert "a" in ids
    assert "b" not in ids
    assert "c" not in ids


def test_low_signal_passage_helper() -> None:
    assert is_low_signal_passage("tiny", min_tokens=2) is True
    assert is_low_signal_passage("this has enough tokens", min_tokens=2) is False


def test_weak_dedup_collapses_punctuation_variants() -> None:
    query = "evaporation surface"
    candidates = [
        {"chunk_id": "x1", "text": "Evaporation at surface!"},
        {"chunk_id": "x2", "text": "evaporation at surface"},
    ]

    ranked_exact = rerank_candidates(
        query,
        candidates,
        top_n=10,
        deduplicate=True,
        dedup_mode="exact",
        min_tokens=2,
    )
    ranked_weak = rerank_candidates(
        query,
        candidates,
        top_n=10,
        deduplicate=True,
        dedup_mode="weak",
        min_tokens=2,
    )

    assert len(ranked_exact) == 2
    assert len(ranked_weak) == 1
