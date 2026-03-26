from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.retrieval.metrics import ndcg_at_k, recall_at_k


def _read_jsonl(path: Path) -> list[dict]:
    rows: list[dict] = []
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            if not line.strip():
                continue
            rows.append(json.loads(line))
    return rows


def evaluate(predictions: list[dict], k: int) -> dict[str, float]:
    pred_lists: list[list[str]] = []
    gold_sets: list[set[str]] = []
    gold_ranked: list[list[str]] = []

    for row in predictions:
        predicted = [str(item) for item in row.get("predicted", [])]
        gold = [str(item) for item in row.get("gold", [])]
        pred_lists.append(predicted)
        gold_sets.append(set(gold))
        gold_ranked.append(gold)

    return {
        "recall_at_k": recall_at_k(pred_lists, gold_sets, k),
        "ndcg_at_k": ndcg_at_k(pred_lists, gold_ranked, k),
    }


def _write_metrics(path: Path, metrics: dict[str, float], *, k: int, total_queries: int) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=["metric", "value", "k", "queries"])
        writer.writeheader()
        writer.writerow({"metric": "recall_at_k", "value": metrics["recall_at_k"], "k": k, "queries": total_queries})
        writer.writerow({"metric": "ndcg_at_k", "value": metrics["ndcg_at_k"], "k": k, "queries": total_queries})


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate retrieval predictions against gold evidence")
    parser.add_argument("--predictions", required=True, help="Path to predictions JSONL")
    parser.add_argument("--k", type=int, default=10, help="Cutoff value K")
    parser.add_argument("--out-csv", required=True, help="Path for metrics CSV output")
    args = parser.parse_args()

    rows = _read_jsonl(Path(args.predictions))
    metrics = evaluate(rows, args.k)
    _write_metrics(Path(args.out_csv), metrics, k=args.k, total_queries=len(rows))
    print(
        f"queries={len(rows)} recall_at_{args.k}={metrics['recall_at_k']:.4f} "
        f"ndcg_at_{args.k}={metrics['ndcg_at_k']:.4f}"
    )


if __name__ == "__main__":
    main()
