from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.config.settings import get_settings
from backend.retrieval.embedding import embed_text
from backend.retrieval.qdrant_store import (
    QdrantConfig,
    create_client,
    ensure_collection,
    upsert_points,
)


def _load_chunks(path: Path) -> list[dict]:
    rows: list[dict] = []
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            if not line.strip():
                continue
            rows.append(json.loads(line))
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description="Embed and index chunks into Qdrant")
    parser.add_argument("--input", required=True, help="Path to chunks JSONL")
    parser.add_argument("--batch-size", type=int, default=64)
    parser.add_argument("--collection", default=None)
    parser.add_argument("--url", default=None)
    parser.add_argument("--dimensions", type=int, default=None)
    args = parser.parse_args()

    settings = get_settings()
    dims = args.dimensions or settings.embedding_dimensions
    config = QdrantConfig(
        url=args.url or settings.qdrant_url,
        collection_name=args.collection or settings.qdrant_collection,
        vector_size=dims,
        api_key=settings.qdrant_api_key,
    )

    client = create_client(config)
    ensure_collection(client, config)
    rows = _load_chunks(Path(args.input))

    points: list[dict] = []
    for row in rows:
        points.append(
            {
                "id": row["chunk_id"],
                "vector": embed_text(row["text"], dimensions=dims),
                "payload": {
                    "doc_id": row["doc_id"],
                    "chunk_id": row["chunk_id"],
                    "text": row["text"],
                    "source": row.get("source", "unknown"),
                    "modality": row.get("modality", "text"),
                    "language": row.get("language", "en"),
                    "metadata": row.get("metadata", {}),
                },
            }
        )

    total = len(points)
    if total == 0:
        print("No points to index")
        return

    for start in range(0, total, args.batch_size):
        end = min(start + args.batch_size, total)
        upsert_points(
            client,
            collection_name=config.collection_name,
            points=points[start:end],
        )

    print(f"Indexed points={total} collection={config.collection_name}")


if __name__ == "__main__":
    main()
