from __future__ import annotations

from fastapi.testclient import TestClient

from backend.api.main import create_app


def _payload() -> dict:
    return {
        "question": "What causes evaporation?",
        "evidence": [
            {
                "id": "E1",
                "text": "Evaporation happens at the surface when molecules gain energy.",
                "source": "ScienceQA",
                "score": 0.9,
            }
        ],
    }


def test_auth_required_rejects_missing_key(monkeypatch) -> None:
    from backend.config.settings import get_settings

    get_settings.cache_clear()
    monkeypatch.setenv("OMNI_API_AUTH_REQUIRED", "true")
    monkeypatch.setenv("OMNI_API_AUTH_KEY", "secret123")
    app = create_app()
    client = TestClient(app)

    response = client.post("/query", json=_payload())
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "UNAUTHORIZED"
    get_settings.cache_clear()


def test_auth_required_accepts_valid_key(monkeypatch) -> None:
    from backend.config.settings import get_settings

    get_settings.cache_clear()
    monkeypatch.setenv("OMNI_API_AUTH_REQUIRED", "true")
    monkeypatch.setenv("OMNI_API_AUTH_KEY", "secret123")
    app = create_app()
    client = TestClient(app)

    response = client.post("/query", json=_payload(), headers={"x-api-key": "secret123"})
    assert response.status_code == 200
    get_settings.cache_clear()


def test_payload_limit_enforced(monkeypatch) -> None:
    from backend.config.settings import get_settings

    get_settings.cache_clear()
    monkeypatch.setenv("OMNI_MAX_QUESTION_CHARS", "10")
    app = create_app()
    client = TestClient(app)

    response = client.post(
        "/query",
        json={
            "question": "This question is definitely longer than ten characters",
            "evidence": _payload()["evidence"],
        },
    )
    assert response.status_code == 413
    assert response.json()["error"]["code"] == "PAYLOAD_TOO_LARGE"
    get_settings.cache_clear()
