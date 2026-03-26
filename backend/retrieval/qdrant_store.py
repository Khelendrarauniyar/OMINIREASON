from __future__ import annotations

from dataclasses import dataclass
from time import sleep
from typing import Any

from qdrant_client import QdrantClient
from qdrant_client.http.models import Distance, PointStruct, VectorParams


@dataclass(frozen=True)
class QdrantConfig:
    url: str
    collection_name: str
    vector_size: int
    api_key: str | None = None


def _call_with_retry(func, *, retries: int = 3, backoff_seconds: float = 0.5):
    last_exc: Exception | None = None
    attempts = max(1, retries)
    for attempt in range(attempts):
        try:
            return func()
        except Exception as exc:
            last_exc = exc
            if attempt < attempts - 1:
                sleep(max(0.0, backoff_seconds) * (attempt + 1))
    if last_exc is not None:
        raise last_exc
    raise RuntimeError("Unexpected retry state")


def create_client(config: QdrantConfig) -> QdrantClient:
    return QdrantClient(url=config.url, api_key=config.api_key)


def create_client_with_retry(
    config: QdrantConfig,
    *,
    retries: int = 3,
    backoff_seconds: float = 0.5,
) -> QdrantClient:
    client = create_client(config)
    _call_with_retry(client.get_collections, retries=retries, backoff_seconds=backoff_seconds)
    return client


def ensure_collection(
    client: QdrantClient,
    config: QdrantConfig,
    *,
    retries: int = 3,
    backoff_seconds: float = 0.5,
) -> None:
    collections = _call_with_retry(
        client.get_collections,
        retries=retries,
        backoff_seconds=backoff_seconds,
    )
    names = {entry.name for entry in collections.collections}
    if config.collection_name in names:
        return

    _call_with_retry(
        lambda: client.create_collection(
            collection_name=config.collection_name,
            vectors_config=VectorParams(size=config.vector_size, distance=Distance.COSINE),
        ),
        retries=retries,
        backoff_seconds=backoff_seconds,
    )


def upsert_points(
    client: QdrantClient,
    *,
    collection_name: str,
    points: list[dict[str, Any]],
) -> None:
    payload = [
        PointStruct(id=point["id"], vector=point["vector"], payload=point["payload"])
        for point in points
    ]
    if not payload:
        return
    _call_with_retry(
        lambda: client.upsert(collection_name=collection_name, points=payload, wait=True),
        retries=3,
        backoff_seconds=0.5,
    )


def get_collection_runtime_info(
    client: QdrantClient,
    *,
    collection_name: str,
    retries: int = 3,
    backoff_seconds: float = 0.5,
) -> dict[str, Any]:
    info = _call_with_retry(
        lambda: client.get_collection(collection_name=collection_name),
        retries=retries,
        backoff_seconds=backoff_seconds,
    )

    vector_size = None
    distance = None
    try:
        vectors = info.config.params.vectors
        vector_size = getattr(vectors, "size", None)
        distance = str(getattr(vectors, "distance", ""))
    except Exception:
        vector_size = None
        distance = None

    points_count = getattr(info, "points_count", None)
    status = str(getattr(info, "status", ""))

    return {
        "collection": collection_name,
        "vector_size": vector_size,
        "distance": distance,
        "points_count": points_count,
        "status": status,
    }
