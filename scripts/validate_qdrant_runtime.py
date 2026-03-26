from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.config.settings import get_settings
from backend.retrieval.qdrant_store import (
    QdrantConfig,
    create_client_with_retry,
    ensure_collection,
    get_collection_runtime_info,
)


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate live Qdrant runtime connectivity and schema")
    parser.add_argument("--url", default=None)
    parser.add_argument("--collection", default=None)
    parser.add_argument("--vector-size", type=int, default=None)
    parser.add_argument("--retries", type=int, default=3)
    parser.add_argument("--backoff-seconds", type=float, default=0.5)
    parser.add_argument("--out-json", default="reports/qdrant_runtime_validation.json")
    args = parser.parse_args()

    settings = get_settings()
    config = QdrantConfig(
        url=args.url or settings.qdrant_url,
        collection_name=args.collection or settings.qdrant_collection,
        vector_size=args.vector_size or settings.embedding_dimensions,
        api_key=settings.qdrant_api_key,
    )

    client = create_client_with_retry(
        config,
        retries=args.retries,
        backoff_seconds=args.backoff_seconds,
    )
    ensure_collection(
        client,
        config,
        retries=args.retries,
        backoff_seconds=args.backoff_seconds,
    )
    info = get_collection_runtime_info(
        client,
        collection_name=config.collection_name,
        retries=args.retries,
        backoff_seconds=args.backoff_seconds,
    )

    expected = config.vector_size
    actual = info.get("vector_size")
    schema_ok = actual in {expected, None} if actual is None else actual == expected

    result = {
        "qdrant_url": config.url,
        "collection": config.collection_name,
        "expected_vector_size": expected,
        "runtime": info,
        "checks": {
            "connectivity": True,
            "collection_exists": True,
            "vector_size_match": schema_ok,
        },
    }

    out_path = Path(args.out_json)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(result, ensure_ascii=True, indent=2), encoding="utf-8")

    print(
        f"Qdrant validation complete collection={config.collection_name} "
        f"vector_size_match={result['checks']['vector_size_match']}"
    )


if __name__ == "__main__":
    main()
