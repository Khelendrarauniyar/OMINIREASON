from __future__ import annotations

from backend.retrieval.embedding import embed_text


def test_embed_text_has_fixed_dimensions_and_is_deterministic() -> None:
    vec1 = embed_text("evaporation and heat", dimensions=16)
    vec2 = embed_text("evaporation and heat", dimensions=16)

    assert len(vec1) == 16
    assert vec1 == vec2


def test_embed_text_handles_empty_input() -> None:
    vec = embed_text("", dimensions=8)
    assert vec == [0.0] * 8
