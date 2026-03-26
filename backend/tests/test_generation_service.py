from __future__ import annotations

from backend.generation.service import (
    EvidenceItem,
    EvidenceSufficiencyPolicy,
    analyze_citation_coverage,
    extract_citations,
    generate_grounded_answer,
    validate_citations,
)


def test_generate_grounded_answer_uses_citations() -> None:
    evidence = [
        EvidenceItem(id="E1", text="Evaporation occurs at liquid surface", source="ScienceQA"),
        EvidenceItem(id="E2", text="Wind increases evaporation by moving humid air", source="ScienceQA"),
    ]

    result = generate_grounded_answer("What causes evaporation?", evidence)
    assert result.abstained is False
    assert "[E1]" in result.answer
    assert "[E2]" in result.answer


def test_generate_grounded_answer_abstains_without_evidence() -> None:
    result = generate_grounded_answer("What causes evaporation?", [])
    assert result.abstained is True
    assert "Insufficient evidence" in result.answer


def test_extract_and_validate_citations() -> None:
    answer = "Evaporation occurs at the surface. [E1] Wind can increase rate. [E2]"
    citations = extract_citations(answer)
    assert citations == ["E1", "E2"]

    valid, invalid = validate_citations(answer, {"E1", "E2"})
    assert valid is True
    assert invalid == []

    valid2, invalid2 = validate_citations("Claim [E9]", {"E1"})
    assert valid2 is False
    assert invalid2 == ["E9"]


def test_generation_abstains_when_scores_below_threshold() -> None:
    evidence = [
        EvidenceItem(id="E1", text="Evaporation occurs at liquid surface", source="ScienceQA", score=0.12),
        EvidenceItem(id="E2", text="Wind increases evaporation", source="ScienceQA", score=0.18),
    ]
    policy = EvidenceSufficiencyPolicy(min_evidence_count=1, min_score=0.5)

    result = generate_grounded_answer("What causes evaporation?", evidence, sufficiency_policy=policy)
    assert result.abstained is True
    assert result.abstain_reason is not None
    assert "max evidence score" in result.abstain_reason


def test_generation_abstains_when_evidence_count_too_low() -> None:
    evidence = [
        EvidenceItem(id="E1", text="Evaporation occurs at liquid surface", source="ScienceQA", score=0.82),
    ]
    policy = EvidenceSufficiencyPolicy(min_evidence_count=2)

    result = generate_grounded_answer("What causes evaporation?", evidence, sufficiency_policy=policy)
    assert result.abstained is True
    assert result.abstain_reason is not None
    assert "Insufficient evidence count" in result.abstain_reason


def test_analyze_citation_coverage_detects_uncited_statements() -> None:
    answer = "Evaporation occurs at the surface. [E1] Wind increases evaporation."
    report = analyze_citation_coverage(answer, {"E1"}, require_citations=True)

    assert report.is_valid is False
    assert report.uncited_statements == [2]
    assert report.coverage_ratio == 0.5


def test_analyze_citation_coverage_detects_invalid_citations() -> None:
    answer = "Evaporation occurs at the surface. [E9]"
    report = analyze_citation_coverage(answer, {"E1"}, require_citations=True)

    assert report.is_valid is False
    assert report.invalid_citations == ["E9"]
