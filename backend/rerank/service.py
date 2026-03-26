from __future__ import annotations

from dataclasses import dataclass
import re
from typing import Literal


def _tokenize(text: str) -> set[str]:
    return {token.strip().lower() for token in text.split() if token.strip()}


def _token_count(text: str) -> int:
    return len([token for token in re.split(r"\s+", text.strip()) if token])


def _normalize_text_for_dedup(text: str) -> str:
    return " ".join(text.lower().split())


def _normalize_text_weak(text: str) -> str:
    cleaned = re.sub(r"[^a-z0-9\s]", " ", text.lower())
    return " ".join(cleaned.split())


@dataclass(frozen=True)
class RerankResult:
    chunk_id: str
    score: float


def lexical_overlap_score(query: str, passage: str) -> float:
    q_tokens = _tokenize(query)
    p_tokens = _tokenize(passage)
    if not q_tokens or not p_tokens:
        return 0.0

    intersection = q_tokens.intersection(p_tokens)
    return len(intersection) / len(q_tokens)


def is_low_signal_passage(passage: str, *, min_tokens: int = 4) -> bool:
    if _token_count(passage) < min_tokens:
        return True

    tokens = [token.lower() for token in passage.split() if token.strip()]
    unique_ratio = len(set(tokens)) / len(tokens) if tokens else 0.0
    if unique_ratio < 0.4:
        return True

    alnum = re.sub(r"[^a-zA-Z0-9]", "", passage)
    if not alnum:
        return True

    alpha_chars = sum(1 for ch in alnum if ch.isalpha())
    if alpha_chars / max(len(alnum), 1) < 0.5:
        return True

    return False


def _dedup_key(text: str, mode: Literal["exact", "weak"]) -> str:
    if mode == "weak":
        return _normalize_text_weak(text)
    return _normalize_text_for_dedup(text)


def rerank_candidates(
    query: str,
    candidates: list[dict],
    *,
    top_n: int = 5,
    min_score: float = 0.0,
    deduplicate: bool = True,
    dedup_mode: Literal["exact", "weak"] = "exact",
    min_tokens: int = 4,
) -> list[RerankResult]:
    scored_rows: list[tuple[str, float, str]] = []
    seen_passages: set[str] = set()

    for item in candidates:
        chunk_id = str(item["chunk_id"])
        text = str(item.get("text", ""))

        if is_low_signal_passage(text, min_tokens=min_tokens):
            continue

        if deduplicate:
            normalized = _dedup_key(text, dedup_mode)
            if normalized in seen_passages:
                continue
            seen_passages.add(normalized)

        score = lexical_overlap_score(query, text)
        if score < min_score:
            continue

        scored_rows.append((chunk_id, score, text))

    scored_rows.sort(key=lambda row: row[1], reverse=True)
    return [RerankResult(chunk_id=row[0], score=row[1]) for row in scored_rows[:top_n]]
