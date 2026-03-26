from __future__ import annotations

import argparse
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.config.settings import get_settings
from backend.retrieval.qdrant_store import QdrantConfig, create_client, ensure_collection


def main() -> None:
    parser = argparse.ArgumentParser(description="Provision Qdrant collection for Omni-RAG")
    parser.add_argument("--url", default=None, help="Qdrant URL")
    parser.add_argument("--collection", default=None, help="Collection name")
    parser.add_argument("--vector-size", type=int, default=None, help="Embedding vector size")
    args = parser.parse_args()

    settings = get_settings()
    config = QdrantConfig(
        url=args.url or settings.qdrant_url,
        collection_name=args.collection or settings.qdrant_collection,
        vector_size=args.vector_size or settings.embedding_dimensions,
        api_key=settings.qdrant_api_key,
    )

    client = create_client(config)
    ensure_collection(client, config)
    print(
        f"Collection ready: name={config.collection_name} "
        f"vector_size={config.vector_size} url={config.url}"
    )


if __name__ == "__main__":
    main()
