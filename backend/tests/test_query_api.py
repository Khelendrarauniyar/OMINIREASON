from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from backend.api.main import app, create_app


def _sample_payload() -> dict:
    return {
        "question": "What causes evaporation at the liquid surface?",
        "evidence": [
            {
                "id": "E1",
                "text": "Evaporation happens when molecules at a liquid surface gain enough energy to escape into vapor.",
                "source": "ScienceQA",
                "score": 0.91,
            },
            {
                "id": "E2",
                "text": "Wind can increase evaporation by removing humid air near the liquid surface.",
                "source": "ScienceQA",
                "score": 0.86,
            },
        ],
        "options": {
            "max_statements": 2,
            "min_evidence_count": 1,
            "supported_threshold": 0.55,
            "partial_threshold": 0.30,
            "contradiction_check": True,
            "contradiction_penalty": 0.35,
            "rerank_enabled": True,
            "rerank_top_n": 2,
            "rerank_min_score": 0.0,
            "rerank_deduplicate": True,
            "rerank_dedup_mode": "exact",
            "rerank_min_tokens": 4,
        },
    }


def test_query_endpoint_success_contract() -> None:
    client = TestClient(app)
    response = client.post("/query", json=_sample_payload())

    assert response.status_code == 200
    assert "x-trace-id" in response.headers
    assert response.headers.get("x-cache-hit") in {"false", "true"}

    body = response.json()
    assert "answer" in body
    assert "trace" in body
    assert body["trace"]["trace_id"]
    assert "claim_verification" in body
    assert "timing_ms" in body["trace"]
    assert "total" in body["trace"]["timing_ms"]
    assert "rerank" in body["trace"]
    assert body["trace"]["rerank"]["enabled"] is True


def test_query_endpoint_rejects_missing_evidence() -> None:
    client = TestClient(app)
    payload = {"question": "test", "evidence": []}
    response = client.post("/query", json=payload)

    assert response.status_code == 400
    body = response.json()
    assert body["error"]["code"] == "INVALID_REQUEST"
    assert body["trace_id"]


def test_query_endpoint_cache_hit_on_second_request() -> None:
    client = TestClient(app)
    payload = _sample_payload()

    first = client.post("/query", json=payload)
    second = client.post("/query", json=payload)

    assert first.status_code == 200
    assert second.status_code == 200
    assert second.headers.get("x-cache-hit") == "true"

    body = second.json()
    assert body["trace"]["cache"]["hit"] is True
    assert "total" in body["trace"]["timing_ms"]


def test_query_endpoint_rejects_invalid_model_profile() -> None:
    client = TestClient(app)
    payload = _sample_payload()
    payload["options"]["model_profile"] = "not-a-profile"

    response = client.post("/query", json=payload)

    assert response.status_code == 400
    body = response.json()
    assert body["error"]["code"] == "INVALID_REQUEST"


def test_query_endpoint_rejects_unconfigured_thinking_profile(monkeypatch: pytest.MonkeyPatch) -> None:
    from backend.config.settings import get_settings

    get_settings.cache_clear()
    monkeypatch.setenv("OMNI_GENERATOR_RUNTIME", "openai-compatible")
    monkeypatch.setenv("OMNI_GENERATOR_ENDPOINT", "http://localhost:8001/v1")
    monkeypatch.setenv("OMNI_GENERATOR_MODEL", "Qwen/Qwen3-Omni-30B-A3B-Captioner")
    monkeypatch.delenv("OMNI_GENERATOR_THINKING_ENDPOINT", raising=False)
    monkeypatch.delenv("OMNI_GENERATOR_THINKING_MODEL", raising=False)

    local_app = create_app()
    client = TestClient(local_app)
    payload = _sample_payload()
    payload["options"]["model_profile"] = "thinking"

    response = client.post("/query", json=payload)

    assert response.status_code == 400
    body = response.json()
    assert body["error"]["code"] == "MODEL_PROFILE_UNAVAILABLE"

    get_settings.cache_clear()


def test_query_endpoint_rejects_invalid_reranker_profile() -> None:
    client = TestClient(app)
    payload = _sample_payload()
    payload["options"]["reranker_profile"] = "not-a-profile"

    response = client.post("/query", json=payload)

    assert response.status_code == 400
    body = response.json()
    assert body["error"]["code"] == "INVALID_REQUEST"


def test_query_endpoint_rejects_unconfigured_thinking_reranker_profile(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from backend.config.settings import get_settings

    get_settings.cache_clear()
    monkeypatch.setenv("OMNI_RERANKER_RUNTIME", "openai-compatible")
    monkeypatch.setenv("OMNI_RERANKER_ENDPOINT", "http://localhost:8001/v1")
    monkeypatch.setenv("OMNI_RERANKER_MODEL", "Qwen/Qwen3-Omni-30B-A3B-Captioner")
    monkeypatch.delenv("OMNI_RERANKER_THINKING_ENDPOINT", raising=False)
    monkeypatch.delenv("OMNI_RERANKER_THINKING_MODEL", raising=False)

    local_app = create_app()
    client = TestClient(local_app)
    payload = _sample_payload()
    payload["options"]["reranker_profile"] = "thinking"

    response = client.post("/query", json=payload)

    assert response.status_code == 400
    body = response.json()
    assert body["error"]["code"] == "RERANKER_PROFILE_UNAVAILABLE"

    get_settings.cache_clear()
