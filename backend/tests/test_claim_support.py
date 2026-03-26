from __future__ import annotations

from backend.verification.support import ClaimRecord, Evidence, classify_claim_support, verify_claims


def test_claim_support_supported() -> None:
    claim = ClaimRecord(
        claim_id="C1",
        text="Evaporation happens at the liquid surface when molecules gain energy",
        citations=["E1"],
        is_factual=True,
    )
    evidence = [
        Evidence(
            id="E1",
            text="Evaporation happens when molecules at a liquid surface gain enough energy.",
            source="ScienceQA",
        )
    ]

    result = classify_claim_support(claim, evidence)
    assert result.status == "supported"
    assert result.confidence >= 0.6


def test_claim_support_insufficient_when_non_factual() -> None:
    claim = ClaimRecord(
        claim_id="C2",
        text="Evaporation might be affected by unknown conditions",
        citations=["E1"],
        is_factual=False,
    )
    evidence = [Evidence(id="E1", text="Evaporation occurs at surface.", source="ScienceQA")]

    result = classify_claim_support(claim, evidence)
    assert result.status == "insufficient_evidence"


def test_claim_support_unsupported_when_citation_missing() -> None:
    claim = ClaimRecord(
        claim_id="C3",
        text="Wind increases evaporation",
        citations=["E9"],
        is_factual=True,
    )
    evidence = [Evidence(id="E2", text="Wind can increase evaporation.", source="ScienceQA")]

    result = classify_claim_support(claim, evidence)
    assert result.status == "unsupported"


def test_verify_claims_batch() -> None:
    claims = [
        ClaimRecord(claim_id="C1", text="Evaporation occurs at surface", citations=["E1"], is_factual=True),
        ClaimRecord(claim_id="C2", text="Photosynthesis makes sugar", citations=["E2"], is_factual=True),
    ]
    evidence = [
        Evidence(id="E1", text="Evaporation occurs at the liquid surface.", source="ScienceQA"),
        Evidence(id="E2", text="Photosynthesis produces chemical energy.", source="BioNotes"),
    ]

    results = verify_claims(claims, evidence)
    assert len(results) == 2
