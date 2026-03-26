from __future__ import annotations

from backend.config.settings import get_settings


def test_settings_parses_environment(monkeypatch) -> None:
    get_settings.cache_clear()
    monkeypatch.setenv("OMNI_SERVICE_NAME", "test-service")
    monkeypatch.setenv("OMNI_ENV", "staging")
    monkeypatch.setenv("OMNI_PORT", "9001")
    monkeypatch.setenv("OMNI_DEBUG", "false")
    monkeypatch.setenv("OMNI_MODEL_REGISTRY", "configs/model_registry.yaml")
    monkeypatch.setenv("OMNI_QDRANT_API_KEY", "secret-token")
    monkeypatch.setenv("OMNI_QDRANT_URL", "http://localhost:6333")
    monkeypatch.setenv("OMNI_QDRANT_COLLECTION", "omni_rag_chunks")
    monkeypatch.setenv("OMNI_EMBED_DIM", "256")
    monkeypatch.setenv("OMNI_GENERATOR_RUNTIME", "scaffold")
    monkeypatch.setenv("OMNI_GENERATOR_ENDPOINT", "http://localhost:11434/v1")
    monkeypatch.setenv("OMNI_GENERATOR_API_KEY", "gen-key")
    monkeypatch.setenv("OMNI_GENERATOR_MODEL", "qwen3-omni")
    monkeypatch.setenv("OMNI_GENERATOR_TIMEOUT_SECONDS", "30")
    monkeypatch.setenv("OMNI_GENERATOR_ACTIVE_PROFILE", "captioner")
    monkeypatch.setenv("OMNI_GENERATOR_CAPTIONER_ENDPOINT", "http://localhost:8001/v1")
    monkeypatch.setenv("OMNI_GENERATOR_CAPTIONER_API_KEY", "captioner-key")
    monkeypatch.setenv("OMNI_GENERATOR_CAPTIONER_MODEL", "Qwen/Qwen3-Omni-30B-A3B-Captioner")
    monkeypatch.setenv("OMNI_GENERATOR_THINKING_ENDPOINT", "http://localhost:8002/v1")
    monkeypatch.setenv("OMNI_GENERATOR_THINKING_API_KEY", "thinking-key")
    monkeypatch.setenv("OMNI_GENERATOR_THINKING_MODEL", "Qwen/Qwen3-Omni-30B-A3B-Thinking")
    monkeypatch.setenv("OMNI_RERANKER_RUNTIME", "scaffold")
    monkeypatch.setenv("OMNI_RERANKER_ENDPOINT", "http://localhost:11434/v1")
    monkeypatch.setenv("OMNI_RERANKER_API_KEY", "rerank-key")
    monkeypatch.setenv("OMNI_RERANKER_MODEL", "qwen3-rerank")
    monkeypatch.setenv("OMNI_RERANKER_TIMEOUT_SECONDS", "20")
    monkeypatch.setenv("OMNI_RERANKER_ACTIVE_PROFILE", "captioner")
    monkeypatch.setenv("OMNI_RERANKER_CAPTIONER_ENDPOINT", "http://localhost:8001/v1")
    monkeypatch.setenv("OMNI_RERANKER_CAPTIONER_API_KEY", "rerank-captioner-key")
    monkeypatch.setenv("OMNI_RERANKER_CAPTIONER_MODEL", "Qwen/Qwen3-Omni-30B-A3B-Captioner")
    monkeypatch.setenv("OMNI_RERANKER_THINKING_ENDPOINT", "http://localhost:8002/v1")
    monkeypatch.setenv("OMNI_RERANKER_THINKING_API_KEY", "rerank-thinking-key")
    monkeypatch.setenv("OMNI_RERANKER_THINKING_MODEL", "Qwen/Qwen3-Omni-30B-A3B-Thinking")
    monkeypatch.setenv("OMNI_METRICS_ENABLED", "true")
    monkeypatch.setenv("OMNI_STRUCTURED_LOGS_ENABLED", "false")
    monkeypatch.setenv("OMNI_REDACT_PII_LOGS", "true")
    monkeypatch.setenv("OMNI_LOG_RETENTION_DAYS", "14")

    settings = get_settings()

    assert settings.service_name == "test-service"
    assert settings.environment == "staging"
    assert settings.port == 9001
    assert settings.debug is False
    assert settings.model_registry_path.as_posix().endswith("configs/model_registry.yaml")
    assert settings.qdrant_api_key == "secret-token"
    assert settings.qdrant_url == "http://localhost:6333"
    assert settings.qdrant_collection == "omni_rag_chunks"
    assert settings.embedding_dimensions == 256
    assert settings.generator_runtime == "scaffold"
    assert settings.generator_endpoint == "http://localhost:11434/v1"
    assert settings.generator_api_key == "gen-key"
    assert settings.generator_model == "qwen3-omni"
    assert settings.generator_timeout_seconds == 30
    assert settings.generator_active_profile == "captioner"
    assert settings.generator_captioner_endpoint == "http://localhost:8001/v1"
    assert settings.generator_captioner_api_key == "captioner-key"
    assert settings.generator_captioner_model == "Qwen/Qwen3-Omni-30B-A3B-Captioner"
    assert settings.generator_thinking_endpoint == "http://localhost:8002/v1"
    assert settings.generator_thinking_api_key == "thinking-key"
    assert settings.generator_thinking_model == "Qwen/Qwen3-Omni-30B-A3B-Thinking"
    assert settings.reranker_runtime == "scaffold"
    assert settings.reranker_endpoint == "http://localhost:11434/v1"
    assert settings.reranker_api_key == "rerank-key"
    assert settings.reranker_model == "qwen3-rerank"
    assert settings.reranker_timeout_seconds == 20
    assert settings.reranker_active_profile == "captioner"
    assert settings.reranker_captioner_endpoint == "http://localhost:8001/v1"
    assert settings.reranker_captioner_api_key == "rerank-captioner-key"
    assert settings.reranker_captioner_model == "Qwen/Qwen3-Omni-30B-A3B-Captioner"
    assert settings.reranker_thinking_endpoint == "http://localhost:8002/v1"
    assert settings.reranker_thinking_api_key == "rerank-thinking-key"
    assert settings.reranker_thinking_model == "Qwen/Qwen3-Omni-30B-A3B-Thinking"
    assert settings.metrics_enabled is True
    assert settings.structured_logs_enabled is False
    assert settings.pii_log_redaction_enabled is True
    assert settings.log_retention_days == 14

    get_settings.cache_clear()


def test_settings_loads_secrets_file(tmp_path, monkeypatch) -> None:
    get_settings.cache_clear()
    secrets_file = tmp_path / "secrets.json"
    secrets_file.write_text(
        '{"OMNI_API_AUTH_KEY":"from-file-auth","OMNI_GENERATOR_API_KEY":"from-file-gen"}',
        encoding="utf-8",
    )

    monkeypatch.setenv("OMNI_SECRETS_FILE", str(secrets_file))
    monkeypatch.delenv("OMNI_API_AUTH_KEY", raising=False)
    monkeypatch.delenv("OMNI_GENERATOR_API_KEY", raising=False)

    settings = get_settings()

    assert settings.api_auth_key == "from-file-auth"
    assert settings.generator_api_key == "from-file-gen"
    assert settings.secrets_file == secrets_file

    get_settings.cache_clear()
