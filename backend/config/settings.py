from __future__ import annotations

import json
import os
from pathlib import Path
from dataclasses import dataclass
from functools import lru_cache


def _as_bool(raw: str | None, default: bool = False) -> bool:
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def _as_int(raw: str | None, default: int) -> int:
    if raw is None:
        return default
    try:
        return int(raw)
    except ValueError:
        return default


@dataclass(frozen=True)
class Settings:
    service_name: str
    environment: str
    host: str
    port: int
    debug: bool
    model_registry_path: Path
    qdrant_api_key: str | None
    qdrant_url: str
    qdrant_collection: str
    embedding_dimensions: int
    generator_runtime: str
    generator_endpoint: str | None
    generator_api_key: str | None
    generator_model: str | None
    generator_timeout_seconds: int
    generator_active_profile: str
    generator_captioner_endpoint: str | None
    generator_captioner_api_key: str | None
    generator_captioner_model: str | None
    generator_thinking_endpoint: str | None
    generator_thinking_api_key: str | None
    generator_thinking_model: str | None
    reranker_runtime: str
    reranker_endpoint: str | None
    reranker_api_key: str | None
    reranker_model: str | None
    reranker_timeout_seconds: int
    reranker_active_profile: str
    reranker_captioner_endpoint: str | None
    reranker_captioner_api_key: str | None
    reranker_captioner_model: str | None
    reranker_thinking_endpoint: str | None
    reranker_thinking_api_key: str | None
    reranker_thinking_model: str | None
    api_auth_required: bool
    api_auth_key: str | None
    max_question_chars: int
    max_evidence_items: int
    max_evidence_text_chars: int
    metrics_enabled: bool
    structured_logs_enabled: bool
    secrets_file: Path | None
    pii_log_redaction_enabled: bool
    log_retention_days: int

    @property
    def is_production(self) -> bool:
        return self.environment.lower() == "production"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    secrets_file_raw = os.getenv("OMNI_SECRETS_FILE")
    secrets_file = Path(secrets_file_raw) if secrets_file_raw else None
    secret_values: dict[str, str] = {}
    if secrets_file and secrets_file.exists():
        try:
            loaded = json.loads(secrets_file.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                secret_values = {str(k): str(v) for k, v in loaded.items()}
        except Exception:
            secret_values = {}

    def _env_or_secret(key: str) -> str | None:
        direct = os.getenv(key)
        if direct is not None and direct != "":
            return direct
        fallback = secret_values.get(key)
        return fallback if fallback else None

    # Keep environment handling explicit and dependency-free for early setup.
    return Settings(
        service_name=os.getenv("OMNI_SERVICE_NAME", "omni-rag-backend"),
        environment=os.getenv("OMNI_ENV", "development"),
        host=os.getenv("OMNI_HOST", "127.0.0.1"),
        port=_as_int(os.getenv("OMNI_PORT"), 8000),
        debug=_as_bool(os.getenv("OMNI_DEBUG"), True),
        model_registry_path=Path(
            os.getenv("OMNI_MODEL_REGISTRY", "configs/model_registry.yaml")
        ),
        qdrant_api_key=_env_or_secret("OMNI_QDRANT_API_KEY"),
        qdrant_url=os.getenv("OMNI_QDRANT_URL", "http://localhost:6333"),
        qdrant_collection=os.getenv("OMNI_QDRANT_COLLECTION", "omni_rag_chunks"),
        embedding_dimensions=_as_int(os.getenv("OMNI_EMBED_DIM"), 256),
        generator_runtime=os.getenv("OMNI_GENERATOR_RUNTIME", "scaffold"),
        generator_endpoint=os.getenv("OMNI_GENERATOR_ENDPOINT"),
        generator_api_key=_env_or_secret("OMNI_GENERATOR_API_KEY"),
        generator_model=os.getenv("OMNI_GENERATOR_MODEL"),
        generator_timeout_seconds=_as_int(os.getenv("OMNI_GENERATOR_TIMEOUT_SECONDS"), 45),
        generator_active_profile=os.getenv("OMNI_GENERATOR_ACTIVE_PROFILE", "captioner"),
        generator_captioner_endpoint=os.getenv(
            "OMNI_GENERATOR_CAPTIONER_ENDPOINT",
            os.getenv("OMNI_GENERATOR_ENDPOINT"),
        ),
        generator_captioner_api_key=_env_or_secret("OMNI_GENERATOR_CAPTIONER_API_KEY")
        or _env_or_secret("OMNI_GENERATOR_API_KEY"),
        generator_captioner_model=os.getenv(
            "OMNI_GENERATOR_CAPTIONER_MODEL",
            os.getenv("OMNI_GENERATOR_MODEL"),
        ),
        generator_thinking_endpoint=os.getenv("OMNI_GENERATOR_THINKING_ENDPOINT"),
        generator_thinking_api_key=_env_or_secret("OMNI_GENERATOR_THINKING_API_KEY"),
        generator_thinking_model=os.getenv("OMNI_GENERATOR_THINKING_MODEL"),
        reranker_runtime=os.getenv("OMNI_RERANKER_RUNTIME", "scaffold"),
        reranker_endpoint=os.getenv("OMNI_RERANKER_ENDPOINT"),
        reranker_api_key=_env_or_secret("OMNI_RERANKER_API_KEY"),
        reranker_model=os.getenv("OMNI_RERANKER_MODEL"),
        reranker_timeout_seconds=_as_int(os.getenv("OMNI_RERANKER_TIMEOUT_SECONDS"), 30),
        reranker_active_profile=os.getenv("OMNI_RERANKER_ACTIVE_PROFILE", "captioner"),
        reranker_captioner_endpoint=os.getenv(
            "OMNI_RERANKER_CAPTIONER_ENDPOINT",
            os.getenv("OMNI_RERANKER_ENDPOINT"),
        ),
        reranker_captioner_api_key=_env_or_secret("OMNI_RERANKER_CAPTIONER_API_KEY")
        or _env_or_secret("OMNI_RERANKER_API_KEY"),
        reranker_captioner_model=os.getenv(
            "OMNI_RERANKER_CAPTIONER_MODEL",
            os.getenv("OMNI_RERANKER_MODEL"),
        ),
        reranker_thinking_endpoint=os.getenv("OMNI_RERANKER_THINKING_ENDPOINT"),
        reranker_thinking_api_key=_env_or_secret("OMNI_RERANKER_THINKING_API_KEY"),
        reranker_thinking_model=os.getenv("OMNI_RERANKER_THINKING_MODEL"),
        api_auth_required=_as_bool(os.getenv("OMNI_API_AUTH_REQUIRED"), False),
        api_auth_key=_env_or_secret("OMNI_API_AUTH_KEY"),
        max_question_chars=_as_int(os.getenv("OMNI_MAX_QUESTION_CHARS"), 2000),
        max_evidence_items=_as_int(os.getenv("OMNI_MAX_EVIDENCE_ITEMS"), 20),
        max_evidence_text_chars=_as_int(os.getenv("OMNI_MAX_EVIDENCE_TEXT_CHARS"), 6000),
        metrics_enabled=_as_bool(os.getenv("OMNI_METRICS_ENABLED"), True),
        structured_logs_enabled=_as_bool(os.getenv("OMNI_STRUCTURED_LOGS_ENABLED"), True),
        secrets_file=secrets_file,
        pii_log_redaction_enabled=_as_bool(os.getenv("OMNI_REDACT_PII_LOGS"), True),
        log_retention_days=_as_int(os.getenv("OMNI_LOG_RETENTION_DAYS"), 30),
    )
