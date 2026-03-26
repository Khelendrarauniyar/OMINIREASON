from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.generation.service import EvidenceItem, generate_grounded_answer, validate_citations
from backend.generation.service import EvidenceSufficiencyPolicy
from backend.generation.service import analyze_citation_coverage


def _read_json(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate citation-constrained answer from evidence")
    parser.add_argument("--input", required=True, help="Path to JSON with question and evidence list")
    parser.add_argument("--output", required=True, help="Path to output JSON result")
    parser.add_argument("--max-statements", type=int, default=2)
    parser.add_argument("--min-evidence-count", type=int, default=1)
    parser.add_argument("--min-score", type=float, default=None)
    parser.add_argument("--min-avg-score", type=float, default=None)
    args = parser.parse_args()

    payload = _read_json(Path(args.input))
    question = str(payload.get("question", ""))
    raw_evidence = list(payload.get("evidence", []))

    evidence = [
        EvidenceItem(
            id=str(item["id"]),
            text=str(item["text"]),
            source=str(item.get("source", "unknown")),
            score=float(item["score"]) if "score" in item and item["score"] is not None else None,
        )
        for item in raw_evidence
    ]

    policy = EvidenceSufficiencyPolicy(
        min_evidence_count=args.min_evidence_count,
        min_score=args.min_score,
        min_avg_score=args.min_avg_score,
    )

    result = generate_grounded_answer(
        question,
        evidence,
        max_statements=args.max_statements,
        sufficiency_policy=policy,
    )
    coverage = analyze_citation_coverage(
        result.answer,
        {item.id for item in evidence},
        require_citations=not result.abstained,
    )
    valid, invalid = validate_citations(result.answer, {item.id for item in evidence})

    rejected = (not result.abstained) and (not coverage.is_valid)
    rejection_reason = None
    if rejected:
        if coverage.invalid_citations:
            rejection_reason = f"Invalid citations found: {', '.join(coverage.invalid_citations)}"
        elif coverage.uncited_statements:
            rejection_reason = (
                "Missing citations for statements: "
                + ", ".join(str(i) for i in coverage.uncited_statements)
            )
        else:
            rejection_reason = "Citation validation failed"

    output = {
        "answer": result.answer,
        "reasoning": result.reasoning,
        "citations_used": result.citations_used,
        "abstained": result.abstained,
        "abstain_reason": result.abstain_reason,
        "rejected": rejected,
        "rejection_reason": rejection_reason,
        "sufficiency_policy": {
            "min_evidence_count": policy.min_evidence_count,
            "min_score": policy.min_score,
            "min_avg_score": policy.min_avg_score,
        },
        "citation_validation": {
            "is_valid": coverage.is_valid and valid,
            "invalid_citations": invalid,
            "uncited_statements": coverage.uncited_statements,
            "coverage_ratio": coverage.coverage_ratio,
            "statement_checks": [
                {
                    "index": check.index,
                    "statement": check.statement,
                    "citations": check.citations,
                    "invalid_citations": check.invalid_citations,
                    "is_cited": check.is_cited,
                }
                for check in coverage.statement_checks
            ],
        },
    }

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as handle:
        json.dump(output, handle, ensure_ascii=True, indent=2)

    print(f"Answer generated abstained={result.abstained} citation_valid={valid}")


if __name__ == "__main__":
    main()
