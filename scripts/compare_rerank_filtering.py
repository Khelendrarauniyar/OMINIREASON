from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.retrieval.metrics import ndcg_at_k
from backend.rerank.service import rerank_candidates


def _read_jsonl(path: Path) -> list[dict]:
    rows: list[dict] = []
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            if line.strip():
                rows.append(json.loads(line))
    return rows


def _run_variant(
    rows: list[dict],
    *,
    top_n: int,
    min_score: float,
    deduplicate: bool,
    dedup_mode: str,
    min_tokens: int,
    k: int,
) -> tuple[float, int, int]:
    predicted_lists: list[list[str]] = []
    gold_ranked: list[list[str]] = []
    total_before = 0
    total_after = 0

    for row in rows:
        candidates = list(row.get("candidates", []))
        total_before += len(candidates)
        ranked = rerank_candidates(
            str(row["query"]),
            candidates,
            top_n=top_n,
            min_score=min_score,
            deduplicate=deduplicate,
            dedup_mode=dedup_mode,  # type: ignore[arg-type]
            min_tokens=min_tokens,
        )
        total_after += len(ranked)
        predicted_lists.append([item.chunk_id for item in ranked])
        gold_ranked.append([str(x) for x in row.get("gold", [])])

    score = ndcg_at_k(predicted_lists, gold_ranked, k)
    return score, total_before, total_after


def main() -> None:
    parser = argparse.ArgumentParser(description="Compare reranker quality with and without filtering")
    parser.add_argument("--input", required=True, help="JSONL benchmark with query, candidates, gold")
    parser.add_argument("--out-csv", required=True, help="CSV output path")
    parser.add_argument("--top-n", type=int, default=5)
    parser.add_argument("--min-score", type=float, default=0.0)
    parser.add_argument("--min-tokens", type=int, default=4)
    parser.add_argument("--k", type=int, default=10)
    args = parser.parse_args()

    rows = _read_jsonl(Path(args.input))

    variants = [
        {"name": "baseline_no_filter", "deduplicate": False, "dedup_mode": "exact", "min_tokens": 1, "min_score": 0.0},
        {
            "name": "filter_exact",
            "deduplicate": True,
            "dedup_mode": "exact",
            "min_tokens": args.min_tokens,
            "min_score": args.min_score,
        },
        {
            "name": "filter_weak",
            "deduplicate": True,
            "dedup_mode": "weak",
            "min_tokens": args.min_tokens,
            "min_score": args.min_score,
        },
    ]

    out_path = Path(args.out_csv)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=["variant", "ndcg_at_k", "queries", "candidates_before", "candidates_after"],
        )
        writer.writeheader()

        for variant in variants:
            score, before, after = _run_variant(
                rows,
                top_n=args.top_n,
                min_score=float(variant["min_score"]),
                deduplicate=bool(variant["deduplicate"]),
                dedup_mode=str(variant["dedup_mode"]),
                min_tokens=int(variant["min_tokens"]),
                k=args.k,
            )
            writer.writerow(
                {
                    "variant": variant["name"],
                    "ndcg_at_k": score,
                    "queries": len(rows),
                    "candidates_before": before,
                    "candidates_after": after,
                }
            )

    print("Comparison report generated")


if __name__ == "__main__":
    main()
