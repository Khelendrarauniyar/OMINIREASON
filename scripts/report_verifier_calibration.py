from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.verification.calibration import compute_calibration_report


def _read_jsonl(path: Path) -> list[dict]:
    rows: list[dict] = []
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            if line.strip():
                rows.append(json.loads(line))
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate verifier confidence calibration report")
    parser.add_argument("--input", required=True, help="JSONL with predicted_status, predicted_confidence, gold_status")
    parser.add_argument("--output", required=True, help="Path to calibration report JSON")
    parser.add_argument("--bins", type=int, default=10)
    args = parser.parse_args()

    rows = _read_jsonl(Path(args.input))
    confidences = [float(row["predicted_confidence"]) for row in rows]
    correct = [1 if row["predicted_status"] == row["gold_status"] else 0 for row in rows]

    report = compute_calibration_report(confidences, correct, bin_count=args.bins)

    payload = {
        "sample_count": report.sample_count,
        "accuracy": report.accuracy,
        "brier_score": report.brier_score,
        "ece": report.ece,
        "bins": [
            {
                "start": b.start,
                "end": b.end,
                "count": b.count,
                "avg_confidence": b.avg_confidence,
                "accuracy": b.accuracy,
            }
            for b in report.bins
        ],
    }

    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=True, indent=2)

    print(f"Calibration report generated samples={report.sample_count} ece={report.ece:.4f}")


if __name__ == "__main__":
    main()
