from __future__ import annotations

from pathlib import Path

import pytest

from backend.config.model_registry import load_model_registry


def test_load_model_registry_success() -> None:
    registry = load_model_registry(Path("configs/model_registry.yaml"))
    assert registry.generator.id
    assert registry.embedder.id
    assert registry.reranker.id


def test_load_model_registry_missing_file_raises() -> None:
    with pytest.raises(FileNotFoundError):
        load_model_registry(Path("configs/does_not_exist.yaml"))
