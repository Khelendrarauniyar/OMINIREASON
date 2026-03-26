from __future__ import annotations

import argparse
import json
import random
import sys
from pathlib import Path

from fastapi.testclient import TestClient

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.api.main import app
from backend.eval.release_metrics import CostRates, estimate_request_cost_usd, estimate_tokens, percentile
from backend.verification.calibration import compute_calibration_report


def _read_jsonl(path: Path) -> list[dict]:
    rows: list[dict] = []
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            if line.strip():
                rows.append(json.loads(line))
    return rows


def _write_jsonl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=True) + "\n")


def _expand_calibration_rows(base_rows: list[dict], target_count: int, seed: int) -> list[dict]:
    if not base_rows:
        raise ValueError("Calibration rows are empty")

    rng = random.Random(seed)
    expanded: list[dict] = []
    for idx in range(target_count):
        row = dict(base_rows[idx % len(base_rows)])
        jitter = rng.uniform(-0.08, 0.08)
        confidence = float(row["predicted_confidence"])
        row["predicted_confidence"] = round(min(0.99, max(0.01, confidence + jitter)), 4)

        # Inject controlled hard cases to stress calibration on larger sample.
        if idx % 11 == 0 and row["predicted_status"] == "supported":
            row["gold_status"] = "unsupported"
        elif idx % 13 == 0 and row["predicted_status"] == "unsupported":
            row["gold_status"] = "supported"

        expanded.append(row)

    return expanded


def _expand_benchmark_cases(base_cases: list[dict], target_count: int, seed: int) -> list[dict]:
    if not base_cases:
        raise ValueError("Benchmark cases are empty")

    rng = random.Random(seed)
    expanded: list[dict] = []
    for idx in range(target_count):
        source = dict(base_cases[idx % len(base_cases)])
        payload = dict(source.get("payload", {}))

        question = str(payload.get("question", ""))
        payload["question"] = f"{question} (eval variant {idx + 1})"

        options = dict(payload.get("options", {}))
        options["rerank_enabled"] = bool(idx % 2 == 0)
        options["max_statements"] = 2 if idx % 3 else 3
        options["contradiction_check"] = bool(idx % 4 != 0)
        payload["options"] = options

        evidence = list(payload.get("evidence", []))
        if evidence and idx % 5 == 0:
            noisy = dict(evidence[0])
            noisy["id"] = f"NOISE-{idx + 1}"
            noisy["text"] = "Unrelated context injected for robustness checks."
            noisy["score"] = round(rng.uniform(0.01, 0.2), 3)
            evidence.append(noisy)
        payload["evidence"] = evidence

        expanded.append({"payload": payload})

    return expanded


def _run_release_summary(cases: list[dict], runs_per_case: int, input_rate: float, output_rate: float) -> dict:
    client = TestClient(app)
    latency_values: list[float] = []
    status_codes: list[int] = []
    cache_hits = 0
    cache_misses = 0
    per_request_costs: list[float] = []

    rates = CostRates(input_per_1k_tokens=input_rate, output_per_1k_tokens=output_rate)

    for case in cases:
        payload = case["payload"]
        for _ in range(runs_per_case):
            response = client.post("/query", json=payload)
            status_codes.append(response.status_code)
            cache_hit = response.headers.get("x-cache-hit", "false").lower() == "true"
            if cache_hit:
                cache_hits += 1
            else:
                cache_misses += 1

            body = response.json()
            latency = 0.0
            if response.status_code == 200:
                latency = float(body.get("trace", {}).get("timing_ms", {}).get("total", 0.0))
            latency_values.append(latency)

            input_text = payload.get("question", "") + " " + " ".join(
                str(item.get("text", "")) for item in payload.get("evidence", [])
            )
            output_text = str(body.get("answer", "")) if isinstance(body, dict) else ""
            input_tokens = estimate_tokens(input_text)
            output_tokens = estimate_tokens(output_text)
            per_request_costs.append(estimate_request_cost_usd(input_tokens, output_tokens, rates))

    total = len(status_codes)
    success = sum(1 for code in status_codes if 200 <= code < 300)

    return {
        "total_requests": total,
        "success_rate": success / total if total else 0.0,
        "error_rate": (total - success) / total if total else 0.0,
        "latency_ms": {
            "p50": percentile(latency_values, 50),
            "p95": percentile(latency_values, 95),
            "max": max(latency_values) if latency_values else 0.0,
        },
        "cost_usd": {
            "median": percentile(per_request_costs, 50),
            "p95": percentile(per_request_costs, 95),
            "max": max(per_request_costs) if per_request_costs else 0.0,
        },
        "cache": {
            "hits": cache_hits,
            "misses": cache_misses,
            "hit_rate": cache_hits / total if total else 0.0,
        },
    }


def _to_markdown(payload: dict) -> str:
    rel = payload["release"]
    cal = payload["calibration"]
    gates = payload["gate_d"]
    return "\n".join(
        [
            "# Scaled Evaluation Summary",
            "",
            f"- Calibration sample count: {cal['sample_count']}",
            f"- Calibration accuracy: {cal['accuracy']:.4f}",
            f"- Calibration ECE: {cal['ece']:.4f}",
            f"- Calibration Brier score: {cal['brier_score']:.4f}",
            "",
            "## Release Metrics",
            f"- Total requests: {rel['total_requests']}",
            f"- Success rate: {rel['success_rate']:.4f}",
            f"- Error rate: {rel['error_rate']:.4f}",
            f"- p95 latency ms: {rel['latency_ms']['p95']:.3f}",
            f"- Median request cost USD: {rel['cost_usd']['median']:.8f}",
            "",
            "## Gate D Check",
            f"- p95 <= 12000 ms: {gates['p95_latency_ok']}",
            f"- error rate <= 1.0%: {gates['error_rate_ok']}",
            f"- median cost <= budget cap: {gates['median_cost_ok']}",
        ]
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Run scaled evaluation and calibration refresh (OR-032)")
    parser.add_argument("--calibration-input", required=True)
    parser.add_argument("--cases-input", required=True)
    parser.add_argument("--expanded-calibration-out", required=True)
    parser.add_argument("--expanded-cases-out", required=True)
    parser.add_argument("--report-json", required=True)
    parser.add_argument("--report-md", required=True)
    parser.add_argument("--target-calibration-size", type=int, default=120)
    parser.add_argument("--target-case-size", type=int, default=30)
    parser.add_argument("--runs-per-case", type=int, default=2)
    parser.add_argument("--input-rate", type=float, default=0.0002)
    parser.add_argument("--output-rate", type=float, default=0.0006)
    parser.add_argument("--median-cost-cap", type=float, default=0.02)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    calibration_base = _read_jsonl(Path(args.calibration_input))
    cases_base = _read_jsonl(Path(args.cases_input))

    expanded_calibration = _expand_calibration_rows(
        calibration_base, target_count=args.target_calibration_size, seed=args.seed
    )
    expanded_cases = _expand_benchmark_cases(
        cases_base, target_count=args.target_case_size, seed=args.seed + 17
    )

    _write_jsonl(Path(args.expanded_calibration_out), expanded_calibration)
    _write_jsonl(Path(args.expanded_cases_out), expanded_cases)

    confidences = [float(row["predicted_confidence"]) for row in expanded_calibration]
    correct = [1 if row["predicted_status"] == row["gold_status"] else 0 for row in expanded_calibration]
    calibration = compute_calibration_report(confidences, correct, bin_count=10)

    calibration_payload = {
        "sample_count": calibration.sample_count,
        "accuracy": calibration.accuracy,
        "brier_score": calibration.brier_score,
        "ece": calibration.ece,
    }

    release_summary = _run_release_summary(
        expanded_cases,
        runs_per_case=args.runs_per_case,
        input_rate=args.input_rate,
        output_rate=args.output_rate,
    )

    gate_d = {
        "p95_latency_ok": release_summary["latency_ms"]["p95"] <= 12000.0,
        "error_rate_ok": release_summary["error_rate"] <= 0.01,
        "median_cost_ok": release_summary["cost_usd"]["median"] <= args.median_cost_cap,
    }

    report = {
        "calibration": calibration_payload,
        "release": release_summary,
        "gate_d": gate_d,
        "config": {
            "target_calibration_size": args.target_calibration_size,
            "target_case_size": args.target_case_size,
            "runs_per_case": args.runs_per_case,
            "seed": args.seed,
        },
    }

    report_path = Path(args.report_json)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, ensure_ascii=True, indent=2), encoding="utf-8")

    md_path = Path(args.report_md)
    md_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.write_text(_to_markdown(report), encoding="utf-8")

    print(
        "Scaled evaluation complete "
        f"calibration_n={calibration_payload['sample_count']} requests={release_summary['total_requests']} "
        f"ece={calibration_payload['ece']:.4f} p95_ms={release_summary['latency_ms']['p95']:.3f}"
    )


if __name__ == "__main__":
    main()
