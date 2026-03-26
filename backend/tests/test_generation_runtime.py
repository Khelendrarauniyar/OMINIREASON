from __future__ import annotations

import pytest

from backend.generation.runtime import (
    OpenAICompatibleGenerationRuntime,
    ScaffoldGenerationRuntime,
    build_generation_runtime,
)
from backend.generation.service import EvidenceItem, EvidenceSufficiencyPolicy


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


def test_build_generation_runtime_defaults_to_scaffold(monkeypatch) -> None:
    from backend.config.settings import get_settings

    get_settings.cache_clear()
    monkeypatch.setenv("OMNI_GENERATOR_RUNTIME", "scaffold")
    settings = get_settings()
    runtime = build_generation_runtime(settings)
    assert isinstance(runtime, ScaffoldGenerationRuntime)
    get_settings.cache_clear()


def test_build_generation_runtime_requires_endpoint_and_model(monkeypatch) -> None:
    from backend.config.settings import get_settings

    get_settings.cache_clear()
    monkeypatch.setenv("OMNI_GENERATOR_RUNTIME", "openai-compatible")
    monkeypatch.delenv("OMNI_GENERATOR_ENDPOINT", raising=False)
    monkeypatch.delenv("OMNI_GENERATOR_MODEL", raising=False)
    settings = get_settings()

    with pytest.raises(ValueError):
        build_generation_runtime(settings)
    get_settings.cache_clear()


def test_openai_runtime_parses_answer(monkeypatch) -> None:
    body = {
        "choices": [
            {
                "message": {
                    "content": "Evaporation occurs at the surface. [E1]"
                }
            }
        ]
    }

    def _client_factory(timeout):
        return _DummyClient(body)

    import backend.generation.runtime as runtime_mod

    monkeypatch.setattr(runtime_mod.httpx, "Client", _client_factory)

    runtime = OpenAICompatibleGenerationRuntime(
        base_url="http://example.test/v1",
        model="test-model",
        api_key=None,
        timeout_seconds=10,
    )

    result = runtime.generate(
        "What causes evaporation?",
        [EvidenceItem(id="E1", text="Evaporation at surface", source="ScienceQA", score=0.9)],
        max_statements=1,
        sufficiency_policy=EvidenceSufficiencyPolicy(min_evidence_count=1),
    )

    assert result.abstained is False
    assert "[E1]" in result.answer
