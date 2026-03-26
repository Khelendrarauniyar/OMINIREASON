from __future__ import annotations

import re


def _normalize_tokens(text: str) -> set[str]:
    cleaned = re.sub(r"[^a-z0-9\s]", " ", text.lower())
    return {token for token in cleaned.split() if token}


def _has_negation(tokens: set[str]) -> bool:
    neg_markers = {"not", "no", "never", "none", "cannot", "without"}
    return any(marker in tokens for marker in neg_markers)


def detect_contradiction_signals(claim_text: str, evidence_text: str) -> list[str]:
    claim_tokens = _normalize_tokens(claim_text)
    evidence_tokens = _normalize_tokens(evidence_text)
    signals: list[str] = []

    if not claim_tokens or not evidence_tokens:
        return signals

    # Negation mismatch can indicate direct contradiction.
    if _has_negation(claim_tokens) != _has_negation(evidence_tokens):
        signals.append("negation_mismatch")

    antonym_pairs = [
        ("increase", "decrease"),
        ("higher", "lower"),
        ("gain", "lose"),
        ("present", "absent"),
        ("true", "false"),
    ]

    for a, b in antonym_pairs:
        if a in claim_tokens and b in evidence_tokens:
            signals.append(f"antonym:{a}_{b}")
        if b in claim_tokens and a in evidence_tokens:
            signals.append(f"antonym:{b}_{a}")

    return signals


def contradiction_found(claim_text: str, evidence_texts: list[str]) -> tuple[bool, list[str]]:
    all_signals: list[str] = []
    for text in evidence_texts:
        all_signals.extend(detect_contradiction_signals(claim_text, text))

    unique = sorted(set(all_signals))
    return len(unique) > 0, unique
