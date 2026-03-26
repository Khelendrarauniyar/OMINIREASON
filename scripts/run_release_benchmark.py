from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from fastapi.testclient import TestClient

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.api.main import app
from backend.eval.release_metrics import CostRates, estimate_request_cost_usd, estimate_tokens, percentile


def _read_jsonl(path: Path) -> list[dict]:
    rows: list[dict] = []
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            if line.strip():
                rows.append(json.loads(line))
    return rows


def _to_markdown(summary: dict) -> str:
    return "\n".join(
        [
            "# Release Benchmark Summary",
            "",
            f"- Total requests: {summary['total_requests']}",
            f"- Success rate: {summary['success_rate']:.4f}",
            f"- Error rate: {summary['error_rate']:.4f}",
            f"- p50 latency ms: {summary['latency_ms']['p50']:.3f}",
            f"- p95 latency ms: {summary['latency_ms']['p95']:.3f}",
            f"- Max latency ms: {summary['latency_ms']['max']:.3f}",
            f"- Median request cost USD: {summary['cost_usd']['median']:.8f}",
            "",
            "## Status Counts",
            f"- 2xx: {summary['status_counts']['2xx']}",
            f"- 4xx: {summary['status_counts']['4xx']}",
            f"- 5xx: {summary['status_counts']['5xx']}",
            "",
            "## Cache",
            f"- Cache hits: {summary['cache']['hits']}",
            f"- Cache misses: {summary['cache']['misses']}",
            f"- Hit rate: {summary['cache']['hit_rate']:.4f}",
        ]
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Run release-style benchmark for Omni-RAG API")
    parser.add_argument("--cases", required=True, help="JSONL cases containing query payloads")
    parser.add_argument("--runs-per-case", type=int, default=5)
    parser.add_argument("--out-json", required=True)
    parser.add_argument("--out-md", required=True)
    parser.add_argument("--input-rate", type=float, default=0.0002, help="USD per 1k input tokens")
    parser.add_argument("--output-rate", type=float, default=0.0006, help="USD per 1k output tokens")
    args = parser.parse_args()

    cases = _read_jsonl(Path(args.cases))
    if not cases:
        raise ValueError("No benchmark cases found")

    client = TestClient(app)
    latency_values: list[float] = []
    status_codes: list[int] = []
    cache_hits = 0
    cache_misses = 0
    per_request_costs: list[float] = []
    records: list[dict] = []

    rates = CostRates(input_per_1k_tokens=args.input_rate, output_per_1k_tokens=args.output_rate)

    for case_idx, case in enumerate(cases, start=1):
        payload = case["payload"]
        for run_idx in range(1, args.runs_per_case + 1):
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
            request_cost = estimate_request_cost_usd(input_tokens, output_tokens, rates)
            per_request_costs.append(request_cost)

            records.append(
                {
                    "case": case_idx,
                    "run": run_idx,
                    "status": response.status_code,
                    "latency_ms": latency,
                    "cache_hit": cache_hit,
                    "cost_usd": request_cost,
                }
            )

    total = len(status_codes)
    success = sum(1 for code in status_codes if 200 <= code < 300)
    c4xx = sum(1 for code in status_codes if 400 <= code < 500)
    c5xx = sum(1 for code in status_codes if 500 <= code < 600)

    summary = {
        "total_requests": total,
        "success_rate": success / total if total else 0.0,
        "error_rate": (total - success) / total if total else 0.0,
        "status_counts": {
            "2xx": success,
            "4xx": c4xx,
            "5xx": c5xx,
        },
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
        "records": records,
    }

    out_json = Path(args.out_json)
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(summary, ensure_ascii=True, indent=2), encoding="utf-8")

    out_md = Path(args.out_md)
    out_md.parent.mkdir(parents=True, exist_ok=True)
    out_md.write_text(_to_markdown(summary), encoding="utf-8")

    print(
        f"Benchmark complete requests={total} success_rate={summary['success_rate']:.4f} "
        f"p95_ms={summary['latency_ms']['p95']:.3f}"
    )


if __name__ == "__main__":
    main()
