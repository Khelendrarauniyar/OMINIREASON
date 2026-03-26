from __future__ import annotations

from fastapi.testclient import TestClient

from backend.api.main import create_app
from backend.config.settings import get_settings


def _sample_payload() -> dict:
    return {
        "question": "What causes evaporation at the liquid surface?",
        "evidence": [
            {
                "id": "E1",
                "text": "Evaporation happens when molecules at a liquid surface gain enough energy to escape into vapor.",
                "source": "ScienceQA",
                "score": 0.91,
            }
        ],
    }


def test_metrics_endpoint_exports_query_counters(monkeypatch) -> None:
    get_settings.cache_clear()
    monkeypatch.setenv("OMNI_METRICS_ENABLED", "true")
    app = create_app()
    client = TestClient(app)

    query_response = client.post("/query", json=_sample_payload())
    assert query_response.status_code == 200

    metrics_response = client.get("/metrics")
    assert metrics_response.status_code == 200
    assert metrics_response.headers["content-type"].startswith("text/plain")

    body = metrics_response.text
    assert "omni_query_requests_total" in body
    assert 'route="/query"' in body
    assert 'status_code="200"' in body
    assert "omni_query_latency_ms_count" in body
    get_settings.cache_clear()


def test_metrics_endpoint_exports_error_counters(monkeypatch) -> None:
    get_settings.cache_clear()
    monkeypatch.setenv("OMNI_METRICS_ENABLED", "true")
    app = create_app()
    client = TestClient(app)

    bad_payload = {"question": "test", "evidence": []}
    bad_response = client.post("/query", json=bad_payload)
    assert bad_response.status_code == 400

    metrics_response = client.get("/metrics")
    assert metrics_response.status_code == 200
    assert "omni_query_errors_total" in metrics_response.text
    assert 'code="INVALID_REQUEST"' in metrics_response.text
    get_settings.cache_clear()
