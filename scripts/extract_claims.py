from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.verification.claims import extract_claims


def _read_json(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def main() -> None:
    parser = argparse.ArgumentParser(description="Extract structured claims from generated answer")
    parser.add_argument("--input", required=True, help="Path to JSON containing answer field")
    parser.add_argument("--output", required=True, help="Path to claims JSON output")
    args = parser.parse_args()

    payload = _read_json(Path(args.input))
    answer = str(payload.get("answer", ""))
    claims = extract_claims(answer)

    result = {
        "claim_count": len(claims),
        "claims": [
            {
                "claim_id": claim.claim_id,
                "text": claim.text,
                "citations": claim.citations,
                "is_factual": claim.is_factual,
            }
            for claim in claims
        ],
    }

    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", encoding="utf-8") as handle:
        json.dump(result, handle, ensure_ascii=True, indent=2)

    print(f"Claims extracted={len(claims)}")


if __name__ == "__main__":
    main()
