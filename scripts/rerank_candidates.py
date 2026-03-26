from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.rerank.service import rerank_candidates


def _read_jsonl(path: Path) -> list[dict]:
    rows: list[dict] = []
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            if not line.strip():
                continue
            rows.append(json.loads(line))
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description="Rerank candidate chunks per query")
    parser.add_argument("--input", required=True, help="JSONL with query and candidates")
    parser.add_argument("--output", required=True, help="JSONL reranked output")
    parser.add_argument("--top-n", type=int, default=5)
    parser.add_argument("--min-score", type=float, default=0.0)
    parser.add_argument("--disable-dedup", action="store_true")
    parser.add_argument("--dedup-mode", choices=["exact", "weak"], default="exact")
    parser.add_argument("--min-tokens", type=int, default=4)
    args = parser.parse_args()

    rows = _read_jsonl(Path(args.input))
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    total_before = 0
    total_after = 0
    with output_path.open("w", encoding="utf-8") as out:
        for row in rows:
            query = str(row["query"])
            candidates = list(row.get("candidates", []))
            total_before += len(candidates)
            reranked = rerank_candidates(
                query,
                candidates,
                top_n=args.top_n,
                min_score=args.min_score,
                deduplicate=not args.disable_dedup,
                dedup_mode=args.dedup_mode,
                min_tokens=args.min_tokens,
            )
            total_after += len(reranked)
            payload = {
                "query_id": row.get("query_id"),
                "query": query,
                "reranked": [
                    {"chunk_id": item.chunk_id, "score": item.score} for item in reranked
                ],
            }
            out.write(json.dumps(payload, ensure_ascii=True) + "\n")

    print(
        f"Reranked queries={len(rows)} top_n={args.top_n} "
        f"min_score={args.min_score} dedup_mode={args.dedup_mode} "
        f"before={total_before} after={total_after}"
    )


if __name__ == "__main__":
    main()
