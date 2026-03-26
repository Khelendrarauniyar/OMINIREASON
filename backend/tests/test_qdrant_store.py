from __future__ import annotations

import pytest

from backend.retrieval.qdrant_store import _call_with_retry, get_collection_runtime_info


def test_call_with_retry_eventual_success() -> None:
    state = {"count": 0}

    def flaky():
        state["count"] += 1
        if state["count"] < 3:
            raise RuntimeError("temporary")
        return "ok"

    result = _call_with_retry(flaky, retries=3, backoff_seconds=0.0)
    assert result == "ok"


def test_call_with_retry_raises_after_retries() -> None:
    def always_fail():
        raise RuntimeError("fail")

    with pytest.raises(RuntimeError):
        _call_with_retry(always_fail, retries=2, backoff_seconds=0.0)


def test_get_collection_runtime_info_extracts_fields() -> None:
    class Vectors:
        size = 256
        distance = "Cosine"

    class Params:
        vectors = Vectors()

    class Config:
        params = Params()

    class Info:
        config = Config()
        points_count = 42
        status = "green"

    class FakeClient:
        def get_collection(self, collection_name):
            return Info()

    info = get_collection_runtime_info(FakeClient(), collection_name="omni")
    assert info["collection"] == "omni"
    assert info["vector_size"] == 256
    assert info["points_count"] == 42
