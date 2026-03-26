from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate Gate D thresholds from release benchmark report")
    parser.add_argument("--report", required=True, help="Path to release benchmark JSON report")
    parser.add_argument("--max-p95-ms", type=float, default=12000.0)
    parser.add_argument("--max-error-rate", type=float, default=0.01)
    parser.add_argument("--max-median-cost", type=float, default=0.02)
    parser.add_argument(
        "--skip-cost-check",
        action="store_true",
        help="Skip cost gate when budget cap is not yet defined",
    )
    args = parser.parse_args()

    report_path = Path(args.report)
    if not report_path.exists():
        raise FileNotFoundError(f"Report not found: {report_path}")

    report = json.loads(report_path.read_text(encoding="utf-8"))

    p95_ms = float(report.get("latency_ms", {}).get("p95", 0.0))
    error_rate = float(report.get("error_rate", 0.0))
    median_cost = float(report.get("cost_usd", {}).get("median", 0.0))

    failures: list[str] = []
    if p95_ms > args.max_p95_ms:
        failures.append(f"p95 latency {p95_ms:.3f}ms exceeds {args.max_p95_ms:.3f}ms")
    if error_rate > args.max_error_rate:
        failures.append(f"error rate {error_rate:.4f} exceeds {args.max_error_rate:.4f}")
    if not args.skip_cost_check and median_cost > args.max_median_cost:
        failures.append(
            f"median cost ${median_cost:.8f} exceeds ${args.max_median_cost:.8f}"
        )

    print(
        "Gate D metrics: "
        f"p95_ms={p95_ms:.3f}, error_rate={error_rate:.4f}, median_cost={median_cost:.8f}"
    )

    if failures:
        print("Gate D check failed:")
        for failure in failures:
            print(f"- {failure}")
        raise SystemExit(1)

    print("Gate D check passed")


if __name__ == "__main__":
    main()
