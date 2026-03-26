from __future__ import annotations

import pytest

from backend.rerank.runtime import (
    OpenAICompatibleRerankerRuntime,
    ScaffoldRerankerRuntime,
    build_reranker_runtime,
)


class _DummyResponse:
    def __init__(self, body: dict):
        self._body = body

    def raise_for_status(self) -> None:
        return None

    def json(self) -> dict:
        return self._body


class _DummyClient:
    def __init__(self, body: dict):
        self._body = body

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def post(self, url, json, headers):
        return _DummyResponse(self._body)


def test_build_reranker_runtime_defaults_to_scaffold(monkeypatch) -> None:
    from backend.config.settings import get_settings

    get_settings.cache_clear()
    monkeypatch.setenv("OMNI_RERANKER_RUNTIME", "scaffold")
    settings = get_settings()
    runtime = build_reranker_runtime(settings)
    assert isinstance(runtime, ScaffoldRerankerRuntime)
    get_settings.cache_clear()


def test_build_reranker_runtime_requires_endpoint_and_model(monkeypatch) -> None:
    from backend.config.settings import get_settings

    get_settings.cache_clear()
    monkeypatch.setenv("OMNI_RERANKER_RUNTIME", "openai-compatible")
    monkeypatch.delenv("OMNI_RERANKER_ENDPOINT", raising=False)
    monkeypatch.delenv("OMNI_RERANKER_MODEL", raising=False)
    settings = get_settings()

    with pytest.raises(ValueError):
        build_reranker_runtime(settings)
    get_settings.cache_clear()


def test_openai_reranker_runtime_parses_scores(monkeypatch) -> None:
    body = {
        "choices": [
            {
                "message": {
                    "content": "[{\"chunk_id\":\"c2\",\"score\":0.9},{\"chunk_id\":\"c1\",\"score\":0.7}]"
                }
            }
        ]
    }

    def _client_factory(timeout):
        return _DummyClient(body)

    import backend.rerank.runtime as runtime_mod

    monkeypatch.setattr(runtime_mod.httpx, "Client", _client_factory)

    runtime = OpenAICompatibleRerankerRuntime(
        base_url="http://example.test/v1",
        model="rerank-model",
        api_key=None,
        timeout_seconds=10,
    )

    ranked = runtime.rerank(
        "evaporation",
        [
            {"chunk_id": "c1", "text": "evaporation at surface", "source": "s"},
            {"chunk_id": "c2", "text": "wind affects evaporation", "source": "s"},
        ],
        top_n=2,
        min_score=0.0,
        deduplicate=True,
        dedup_mode="exact",
        min_tokens=1,
    )

    assert ranked[0]["chunk_id"] == "c2"
    assert ranked[0]["score"] >= ranked[1]["score"]


def test_openai_reranker_runtime_uses_selected_overrides(monkeypatch) -> None:
    calls: dict[str, object] = {}

    body = {
        "choices": [
            {
                "message": {
                    "content": "[{\"chunk_id\":\"c1\",\"score\":0.8}]"
                }
            }
        ]
    }

    class _CaptureClient(_DummyClient):
        def post(self, url, json, headers):
            calls["url"] = url
            calls["model"] = json.get("model")
            calls["auth"] = headers.get("Authorization")
            return _DummyResponse(body)

    def _client_factory(timeout):
        return _CaptureClient(body)

    import backend.rerank.runtime as runtime_mod

    monkeypatch.setattr(runtime_mod.httpx, "Client", _client_factory)

    runtime = OpenAICompatibleRerankerRuntime(
        base_url="http://default.test/v1",
        model="default-reranker",
        api_key="default-key",
        timeout_seconds=10,
    )

    _ = runtime.rerank(
        "evaporation",
        [{"chunk_id": "c1", "text": "sample", "source": "s"}],
        top_n=1,
        min_score=0.0,
        deduplicate=True,
        dedup_mode="exact",
        min_tokens=1,
        selected_endpoint="http://override.test/v1",
        selected_model="override-reranker",
        selected_api_key="override-key",
    )

    assert calls["url"] == "http://override.test/v1/chat/completions"
    assert calls["model"] == "override-reranker"
    assert calls["auth"] == "Bearer override-key"
