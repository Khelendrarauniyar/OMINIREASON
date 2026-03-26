from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.verification.support import ClaimRecord, Evidence, verify_claims
from backend.verification.contradiction import contradiction_found


def _read_json(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def main() -> None:
    parser = argparse.ArgumentParser(description="Verify extracted claims against evidence")
    parser.add_argument("--claims", required=True, help="Path to claims JSON")
    parser.add_argument("--evidence", required=True, help="Path to evidence JSON containing evidence list")
    parser.add_argument("--output", required=True, help="Path to verifier output JSON")
    parser.add_argument("--supported-threshold", type=float, default=0.55)
    parser.add_argument("--partial-threshold", type=float, default=0.30)
    parser.add_argument("--enable-contradiction-check", action="store_true")
    parser.add_argument("--contradiction-penalty", type=float, default=0.35)
    args = parser.parse_args()

    claims_payload = _read_json(Path(args.claims))
    evidence_payload = _read_json(Path(args.evidence))

    claims = [
        ClaimRecord(
            claim_id=str(item["claim_id"]),
            text=str(item["text"]),
            citations=[str(c) for c in item.get("citations", [])],
            is_factual=bool(item.get("is_factual", True)),
        )
        for item in claims_payload.get("claims", [])
    ]

    evidence = [
        Evidence(
            id=str(item["id"]),
            text=str(item["text"]),
            source=str(item.get("source", "unknown")),
        )
        for item in evidence_payload.get("evidence", [])
    ]

    results = verify_claims(
        claims,
        evidence,
        supported_threshold=args.supported_threshold,
        partial_threshold=args.partial_threshold,
    )

    claim_text_by_id = {claim.claim_id: claim.text for claim in claims}
    evidence_text_by_id = {item.id: item.text for item in evidence}

    status_counts: dict[str, int] = {
        "supported": 0,
        "partially_supported": 0,
        "unsupported": 0,
        "insufficient_evidence": 0,
    }
    contradiction_count = 0

    serialized_claims = []
    for row in results:
        calibrated_status = row.status
        calibrated_confidence = row.confidence
        contradiction = False
        contradiction_signals: list[str] = []

        if args.enable_contradiction_check:
            evidence_texts = [evidence_text_by_id.get(eid, "") for eid in row.matched_evidence_ids]
            contradiction, contradiction_signals = contradiction_found(
                claim_text_by_id.get(row.claim_id, ""),
                [text for text in evidence_texts if text],
            )
            if contradiction:
                contradiction_count += 1
                calibrated_confidence = max(0.0, row.confidence - args.contradiction_penalty)
                if row.status in {"supported", "partially_supported"}:
                    calibrated_status = "unsupported"

        status_counts[calibrated_status] = status_counts.get(calibrated_status, 0) + 1
        serialized_claims.append(
            {
                "claim_id": row.claim_id,
                "status": row.status,
                "confidence": row.confidence,
                "matched_evidence_ids": row.matched_evidence_ids,
                "note": row.note,
                "contradiction": contradiction,
                "contradiction_signals": contradiction_signals,
                "calibrated_status": calibrated_status,
                "calibrated_confidence": round(calibrated_confidence, 4),
            }
        )

    output = {
        "claim_count": len(results),
        "status_counts": status_counts,
        "contradiction_count": contradiction_count,
        "claims": serialized_claims,
    }

    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", encoding="utf-8") as handle:
        json.dump(output, handle, ensure_ascii=True, indent=2)

    print(f"Verified claims={len(results)}")


if __name__ == "__main__":
    main()
