from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.retrieval.embedding import embed_text


def _read_jsonl(path: Path) -> list[dict]:
    rows: list[dict] = []
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            if not line.strip():
                continue
            rows.append(json.loads(line))
    return rows


def _dot(a: list[float], b: list[float]) -> float:
    return sum(x * y for x, y in zip(a, b))


def main() -> None:
    parser = argparse.ArgumentParser(description="Run local retrieval baseline without Qdrant")
    parser.add_argument("--queries", required=True, help="Path to benchmark queries JSONL")
    parser.add_argument("--chunks", required=True, help="Path to chunk corpus JSONL")
    parser.add_argument("--out", required=True, help="Path to predictions JSONL")
    parser.add_argument("--top-k", type=int, default=10, help="Top K predictions")
    parser.add_argument("--dimensions", type=int, default=256, help="Embedding dimensions")
    args = parser.parse_args()

    queries = _read_jsonl(Path(args.queries))
    chunks = _read_jsonl(Path(args.chunks))

    if not queries:
        raise ValueError("No queries found")
    if not chunks:
        raise ValueError("No chunks found")

    chunk_vectors: list[tuple[str, list[float]]] = []
    for row in chunks:
        chunk_id = str(row["chunk_id"])
        vector = embed_text(str(row["text"]), dimensions=args.dimensions)
        chunk_vectors.append((chunk_id, vector))

    output_path = Path(args.out)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    written = 0
    with output_path.open("w", encoding="utf-8") as out:
        for query in queries:
            qtext = str(query["question"])
            qvec = embed_text(qtext, dimensions=args.dimensions)
            scored = [
                (chunk_id, _dot(qvec, cvec))
                for chunk_id, cvec in chunk_vectors
            ]
            scored.sort(key=lambda x: x[1], reverse=True)
            predicted = [chunk_id for chunk_id, _ in scored[: args.top_k]]

            payload = {
                "query_id": str(query.get("query_id", f"q_{written+1}")),
                "predicted": predicted,
                "gold": [str(x) for x in query.get("gold", [])],
            }
            out.write(json.dumps(payload, ensure_ascii=True) + "\n")
            written += 1

    print(f"Predictions written={written} top_k={args.top_k}")


if __name__ == "__main__":
    main()
