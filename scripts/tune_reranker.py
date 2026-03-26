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
            if not line.strip():
                continue
            rows.append(json.loads(line))
    return rows


def _parse_int_list(raw: str) -> list[int]:
    values = [int(x.strip()) for x in raw.split(",") if x.strip()]
    if not values:
        raise ValueError("No integer values provided")
    return values


def _parse_float_list(raw: str) -> list[float]:
    values = [float(x.strip()) for x in raw.split(",") if x.strip()]
    if not values:
        raise ValueError("No float values provided")
    return values


def main() -> None:
    parser = argparse.ArgumentParser(description="Tune reranker top-n and score threshold")
    parser.add_argument("--input", required=True, help="JSONL benchmark with query, candidates, gold")
    parser.add_argument("--out-csv", required=True, help="CSV path for sweep results")
    parser.add_argument("--top-n-values", default="3,5,10")
    parser.add_argument("--min-score-values", default="0.0,0.1,0.2")
    parser.add_argument("--k", type=int, default=10)
    parser.add_argument("--min-tokens", type=int, default=4)
    args = parser.parse_args()

    rows = _read_jsonl(Path(args.input))
    top_n_values = _parse_int_list(args.top_n_values)
    min_score_values = _parse_float_list(args.min_score_values)

    out_path = Path(args.out_csv)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    with out_path.open("w", newline="", encoding="utf-8") as handle:
        fieldnames = ["top_n", "min_score", "ndcg_at_k", "queries"]
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()

        for top_n in top_n_values:
            for min_score in min_score_values:
                predicted_lists: list[list[str]] = []
                gold_ranked: list[list[str]] = []

                for row in rows:
                    ranked = rerank_candidates(
                        str(row["query"]),
                        list(row.get("candidates", [])),
                        top_n=top_n,
                        min_score=min_score,
                        deduplicate=True,
                        min_tokens=args.min_tokens,
                    )
                    predicted_lists.append([item.chunk_id for item in ranked])
                    gold_ranked.append([str(x) for x in row.get("gold", [])])

                score = ndcg_at_k(predicted_lists, gold_ranked, args.k)
                writer.writerow(
                    {
                        "top_n": top_n,
                        "min_score": min_score,
                        "ndcg_at_k": score,
                        "queries": len(rows),
                    }
                )

    print(f"Sweep complete rows={len(top_n_values) * len(min_score_values)}")


if __name__ == "__main__":
    main()
