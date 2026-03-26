from __future__ import annotations

from backend.verification.claims import extract_claims


def test_extract_claims_with_citations() -> None:
    answer = (
        "Evaporation happens when molecules gain enough energy. [E1] "
        "Wind can increase evaporation by removing humid air. [E2]"
    )
    claims = extract_claims(answer)

    assert len(claims) == 2
    assert claims[0].claim_id == "C1"
    assert claims[0].citations == ["E1"]
    assert claims[1].citations == ["E2"]


def test_extract_claims_marks_non_factual_language() -> None:
    answer = "Evaporation might be affected by conditions. [E1]"
    claims = extract_claims(answer)

    assert len(claims) == 1
    assert claims[0].is_factual is False
