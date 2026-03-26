from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Chunk:
    chunk_id: str
    text: str
    start_token: int
    end_token: int


def _tokenize(text: str) -> list[str]:
    return [t for t in text.split() if t]


def chunk_text(
    text: str,
    *,
    base_chunk_id: str,
    chunk_size: int = 500,
    overlap: int = 100,
) -> list[Chunk]:
    if chunk_size <= 0:
        raise ValueError("chunk_size must be > 0")
    if overlap < 0:
        raise ValueError("overlap must be >= 0")
    if overlap >= chunk_size:
        raise ValueError("overlap must be < chunk_size")

    tokens = _tokenize(text)
    if not tokens:
        return []

    chunks: list[Chunk] = []
    start = 0
    step = chunk_size - overlap
    index = 1

    while start < len(tokens):
        end = min(start + chunk_size, len(tokens))
        chunk_tokens = tokens[start:end]
        chunk_text_value = " ".join(chunk_tokens)
        chunks.append(
            Chunk(
                chunk_id=f"{base_chunk_id}_c{index:02d}",
                text=chunk_text_value,
                start_token=start,
                end_token=end,
            )
        )
        if end == len(tokens):
            break
        start += step
        index += 1

    return chunks
