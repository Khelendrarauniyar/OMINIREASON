from __future__ import annotations

from dataclasses import dataclass
import re


@dataclass(frozen=True)
class Claim:
    claim_id: str
    text: str
    citations: list[str]
    is_factual: bool


def _split_statements(answer: str) -> list[str]:
    rough_parts = [part.strip() for part in re.split(r"(?<=[.!?])\s+", answer.strip()) if part.strip()]
    if not rough_parts:
        return []

    normalized: list[str] = []
    for part in rough_parts:
        leading = re.match(r"^(\s*(?:\[E\d+\]\s*)+)(.*)$", part)
        if leading and normalized:
            cits = re.findall(r"\[(E\d+)\]", leading.group(1))
            if cits:
                normalized[-1] = f"{normalized[-1]} {' '.join(f'[{c}]' for c in cits)}".strip()
            remainder = leading.group(2).strip()
            if remainder:
                normalized.append(remainder)
            continue
        normalized.append(part)

    return normalized


def _extract_citations(text: str) -> list[str]:
    return re.findall(r"\[(E\d+)\]", text)


def _strip_citations(text: str) -> str:
    return re.sub(r"\s*\[(E\d+)\]", "", text).strip()


def _is_factual_claim(text: str) -> bool:
    lowered = text.lower()
    non_factual_markers = [
        "maybe",
        "might",
        "possibly",
        "could be",
        "i think",
        "unknown",
        "insufficient evidence",
    ]
    return not any(marker in lowered for marker in non_factual_markers)


def extract_claims(answer: str) -> list[Claim]:
    statements = _split_statements(answer)
    claims: list[Claim] = []
    for idx, statement in enumerate(statements, start=1):
        citations = _extract_citations(statement)
        claim_text = _strip_citations(statement)
        if not claim_text:
            continue
        claims.append(
            Claim(
                claim_id=f"C{idx}",
                text=claim_text,
                citations=citations,
                is_factual=_is_factual_claim(claim_text),
            )
        )
    return claims
