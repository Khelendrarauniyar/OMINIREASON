from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import yaml


@dataclass(frozen=True)
class ModelSpec:
    id: str
    provider: str
    checkpoint: str
    revision: str


@dataclass(frozen=True)
class ModelRegistry:
    generator: ModelSpec
    embedder: ModelSpec
    reranker: ModelSpec


def _parse_model_spec(name: str, raw: dict) -> ModelSpec:
    required = ["id", "provider", "checkpoint", "revision"]
    missing = [field for field in required if not raw.get(field)]
    if missing:
        raise ValueError(f"Model '{name}' missing fields: {', '.join(missing)}")

    return ModelSpec(
        id=str(raw["id"]),
        provider=str(raw["provider"]),
        checkpoint=str(raw["checkpoint"]),
        revision=str(raw["revision"]),
    )


def load_model_registry(path: Path) -> ModelRegistry:
    if not path.exists():
        raise FileNotFoundError(f"Model registry not found: {path}")

    with path.open("r", encoding="utf-8") as handle:
        loaded = yaml.safe_load(handle) or {}

    models = loaded.get("models") if isinstance(loaded, dict) else None
    if not isinstance(models, dict):
        raise ValueError("Model registry file must contain a top-level 'models' mapping")

    for key in ("generator", "embedder", "reranker"):
        if key not in models:
            raise ValueError(f"Model registry missing required model: {key}")

    return ModelRegistry(
        generator=_parse_model_spec("generator", models["generator"]),
        embedder=_parse_model_spec("embedder", models["embedder"]),
        reranker=_parse_model_spec("reranker", models["reranker"]),
    )
