from __future__ import annotations

from dataclasses import dataclass
import re
from typing import Literal


SupportStatus = Literal[
    "supported",
    "partially_supported",
    "unsupported",
    "insufficient_evidence",
]


@dataclass(frozen=True)
class Evidence:
    id: str
    text: str
    source: str


@dataclass(frozen=True)
class ClaimRecord:
    claim_id: str
    text: str
    citations: list[str]
    is_factual: bool


@dataclass(frozen=True)
class ClaimSupportResult:
    claim_id: str
    status: SupportStatus
    confidence: float
    matched_evidence_ids: list[str]
    note: str


def _tokenize(text: str) -> set[str]:
    cleaned = re.sub(r"[^a-z0-9\s]", " ", text.lower())
    return {token for token in cleaned.split() if token}


def _overlap_ratio(claim_text: str, evidence_text: str) -> float:
    c = _tokenize(claim_text)
    e = _tokenize(evidence_text)
    if not c or not e:
        return 0.0
    return len(c.intersection(e)) / len(c)


def classify_claim_support(
    claim: ClaimRecord,
    evidence: list[Evidence],
    *,
    supported_threshold: float = 0.55,
    partial_threshold: float = 0.30,
) -> ClaimSupportResult:
    if not claim.is_factual:
        return ClaimSupportResult(
            claim_id=claim.claim_id,
            status="insufficient_evidence",
            confidence=0.5,
            matched_evidence_ids=[],
            note="Claim marked non-factual; verifier skipped strict support check.",
        )

    if not evidence:
        return ClaimSupportResult(
            claim_id=claim.claim_id,
            status="insufficient_evidence",
            confidence=0.0,
            matched_evidence_ids=[],
            note="No evidence provided.",
        )

    scored = []
    for item in evidence:
        score = _overlap_ratio(claim.text, item.text)
        scored.append((item.id, score))

    scored.sort(key=lambda x: x[1], reverse=True)
    best_id, best_score = scored[0]

    matched = [eid for eid, score in scored if score >= partial_threshold]

    if claim.citations:
        citation_matches = [eid for eid in claim.citations if eid in {ev.id for ev in evidence}]
        if not citation_matches:
            return ClaimSupportResult(
                claim_id=claim.claim_id,
                status="unsupported",
                confidence=0.9,
                matched_evidence_ids=[],
                note="Claim cites evidence ids that are unavailable in provided evidence set.",
            )

    if best_score >= supported_threshold:
        status: SupportStatus = "supported"
        confidence = min(1.0, 0.6 + best_score * 0.4)
    elif best_score >= partial_threshold:
        status = "partially_supported"
        confidence = min(1.0, 0.4 + best_score * 0.4)
    else:
        status = "unsupported"
        confidence = max(0.0, 0.2 + best_score * 0.4)

    return ClaimSupportResult(
        claim_id=claim.claim_id,
        status=status,
        confidence=round(confidence, 4),
        matched_evidence_ids=matched or [best_id],
        note=f"Best lexical overlap score={best_score:.4f}",
    )


def verify_claims(
    claims: list[ClaimRecord],
    evidence: list[Evidence],
    *,
    supported_threshold: float = 0.55,
    partial_threshold: float = 0.30,
) -> list[ClaimSupportResult]:
    return [
        classify_claim_support(
            claim,
            evidence,
            supported_threshold=supported_threshold,
            partial_threshold=partial_threshold,
        )
        for claim in claims
    ]
