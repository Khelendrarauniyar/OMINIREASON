from __future__ import annotations

from dataclasses import dataclass
import re


CITATION_PATTERN = re.compile(r"\[(E\d+)\]")


@dataclass(frozen=True)
class EvidenceItem:
    id: str
    text: str
    source: str
    score: float | None = None


@dataclass(frozen=True)
class EvidenceSufficiencyPolicy:
    min_evidence_count: int = 1
    min_score: float | None = None
    min_avg_score: float | None = None


@dataclass(frozen=True)
class GenerationResult:
    answer: str
    reasoning: str
    citations_used: list[str]
    abstained: bool
    abstain_reason: str | None = None


@dataclass(frozen=True)
class StatementCitationCheck:
    index: int
    statement: str
    citations: list[str]
    invalid_citations: list[str]
    is_cited: bool


@dataclass(frozen=True)
class CitationValidationResult:
    is_valid: bool
    invalid_citations: list[str]
    uncited_statements: list[int]
    statement_checks: list[StatementCitationCheck]
    coverage_ratio: float


def extract_citations(text: str) -> list[str]:
    return CITATION_PATTERN.findall(text)


def validate_citations(answer: str, evidence_ids: set[str]) -> tuple[bool, list[str]]:
    result = analyze_citation_coverage(answer, evidence_ids)
    return result.is_valid, result.invalid_citations


def _split_statements(answer: str) -> list[str]:
    rough_parts = [part.strip() for part in re.split(r"(?<=[.!?])\s+", answer.strip()) if part.strip()]
    if not rough_parts:
        return []

    normalized: list[str] = []
    for part in rough_parts:
        leading = re.match(r"^(\s*(?:\[E\d+\]\s*)+)(.*)$", part)
        if leading and normalized:
            leading_citations = " ".join(extract_citations(leading.group(1)))
            citation_tokens = " ".join(f"[{cid}]" for cid in leading_citations.split())
            if citation_tokens:
                normalized[-1] = f"{normalized[-1]} {citation_tokens}".strip()

            remainder = leading.group(2).strip()
            if remainder:
                normalized.append(remainder)
            continue

        normalized.append(part)

    return normalized


def analyze_citation_coverage(
    answer: str,
    evidence_ids: set[str],
    *,
    require_citations: bool = True,
) -> CitationValidationResult:
    statements = _split_statements(answer)
    if not statements:
        return CitationValidationResult(
            is_valid=not require_citations,
            invalid_citations=[],
            uncited_statements=[] if not require_citations else [0],
            statement_checks=[],
            coverage_ratio=1.0 if not require_citations else 0.0,
        )

    checks: list[StatementCitationCheck] = []
    invalid_global: list[str] = []
    uncited_statements: list[int] = []

    for idx, statement in enumerate(statements, start=1):
        citations = extract_citations(statement)
        invalid = [cid for cid in citations if cid not in evidence_ids]
        if invalid:
            invalid_global.extend(invalid)

        is_cited = len(citations) > 0
        if require_citations and not is_cited:
            uncited_statements.append(idx)

        checks.append(
            StatementCitationCheck(
                index=idx,
                statement=statement,
                citations=citations,
                invalid_citations=invalid,
                is_cited=is_cited,
            )
        )

    cited_count = sum(1 for check in checks if check.is_cited)
    coverage_ratio = cited_count / len(checks)
    invalid_unique = sorted(set(invalid_global))

    is_valid = len(invalid_unique) == 0 and (not require_citations or len(uncited_statements) == 0)
    return CitationValidationResult(
        is_valid=is_valid,
        invalid_citations=invalid_unique,
        uncited_statements=uncited_statements,
        statement_checks=checks,
        coverage_ratio=coverage_ratio,
    )


def _normalize_sentence(text: str) -> str:
    cleaned = " ".join(text.split())
    return cleaned.rstrip(".")


def assess_evidence_sufficiency(
    evidence: list[EvidenceItem], policy: EvidenceSufficiencyPolicy
) -> tuple[bool, str | None]:
    if len(evidence) < policy.min_evidence_count:
        return (
            False,
            f"Insufficient evidence count: required={policy.min_evidence_count} found={len(evidence)}",
        )

    scored = [item.score for item in evidence if item.score is not None]

    if policy.min_score is not None and scored:
        if max(scored) < policy.min_score:
            return (
                False,
                f"Insufficient max evidence score: required>={policy.min_score} found={max(scored):.4f}",
            )

    if policy.min_avg_score is not None and scored:
        avg_score = sum(scored) / len(scored)
        if avg_score < policy.min_avg_score:
            return (
                False,
                f"Insufficient average evidence score: required>={policy.min_avg_score} found={avg_score:.4f}",
            )

    return True, None


def generate_grounded_answer(
    question: str,
    evidence: list[EvidenceItem],
    *,
    max_statements: int = 2,
    sufficiency_policy: EvidenceSufficiencyPolicy | None = None,
) -> GenerationResult:
    policy = sufficiency_policy or EvidenceSufficiencyPolicy()
    is_sufficient, insufficiency_reason = assess_evidence_sufficiency(evidence, policy)
    if not is_sufficient:
        return GenerationResult(
            answer="Insufficient evidence to answer the question confidently.",
            reasoning=insufficiency_reason or "No supporting evidence was provided.",
            citations_used=[],
            abstained=True,
            abstain_reason=insufficiency_reason,
        )

    selected = evidence[:max_statements]
    statements: list[str] = []
    citations: list[str] = []

    for item in selected:
        sentence = _normalize_sentence(item.text)
        statements.append(f"{sentence}. [{item.id}]")
        citations.append(item.id)

    answer = " ".join(statements)
    reasoning = (
        f"Answer synthesized from {len(selected)} retrieved evidence passage(s) "
        f"for question: {question}"
    )

    return GenerationResult(
        answer=answer,
        reasoning=reasoning,
        citations_used=citations,
        abstained=False,
        abstain_reason=None,
    )
