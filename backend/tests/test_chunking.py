from __future__ import annotations

from backend.retrieval.chunking import chunk_text


def test_chunk_text_creates_overlapping_chunks() -> None:
    text = " ".join([f"tok{i}" for i in range(1, 13)])
    chunks = chunk_text(text, base_chunk_id="doc_1", chunk_size=5, overlap=2)

    assert len(chunks) == 4
    assert chunks[0].chunk_id == "doc_1_c01"
    assert chunks[0].start_token == 0
    assert chunks[1].start_token == 3


def test_chunk_text_rejects_invalid_parameters() -> None:
    try:
        chunk_text("hello world", base_chunk_id="d", chunk_size=3, overlap=3)
        assert False, "Expected ValueError"
    except ValueError:
        assert True
