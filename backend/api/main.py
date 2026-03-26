from __future__ import annotations

import copy
from dataclasses import dataclass
import hashlib
import json
import logging
from threading import Lock
from time import perf_counter
from typing import Any
import uuid

from fastapi import FastAPI, Request, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from backend.config.settings import get_settings
from backend.generation.service import (
    EvidenceItem,
    EvidenceSufficiencyPolicy,
    analyze_citation_coverage,
)
from backend.generation.runtime import build_generation_runtime
from backend.rerank.runtime import build_reranker_runtime
from backend.verification.claims import extract_claims
from backend.verification.contradiction import contradiction_found
from backend.verification.support import ClaimRecord, Evidence, verify_claims


logger = logging.getLogger("omni.api")


class MetricsStore:
    def __init__(self) -> None:
        self._lock = Lock()
        self._request_counts: dict[tuple[str, int], int] = {}
        self._error_counts: dict[str, int] = {}
        self._cache_hits_total = 0
        self._latency_sum_ms = 0.0
        self._latency_count = 0
        self._stage_sum_ms: dict[str, float] = {}

    def observe_request(
        self,
        *,
        route: str,
        status_code: int,
        latency_ms: float,
        cache_hit: bool,
        stage_ms: dict[str, float] | None,
    ) -> None:
        with self._lock:
            key = (route, status_code)
            self._request_counts[key] = self._request_counts.get(key, 0) + 1
            self._latency_sum_ms += latency_ms
            self._latency_count += 1
            if cache_hit:
                self._cache_hits_total += 1
            if stage_ms:
                for stage, value in stage_ms.items():
                    self._stage_sum_ms[stage] = self._stage_sum_ms.get(stage, 0.0) + float(value)

    def observe_error(self, *, code: str) -> None:
        with self._lock:
            self._error_counts[code] = self._error_counts.get(code, 0) + 1

    def render_prometheus(self, *, service: str, environment: str) -> str:
        with self._lock:
            lines = [
                "# HELP omni_query_requests_total Total number of query requests by status.",
                "# TYPE omni_query_requests_total counter",
            ]
            for (route, status_code), count in sorted(self._request_counts.items()):
                lines.append(
                    f'omni_query_requests_total{{service="{service}",environment="{environment}",route="{route}",status_code="{status_code}"}} {count}'
                )

            lines.extend(
                [
                    "# HELP omni_query_cache_hits_total Total number of cache hits.",
                    "# TYPE omni_query_cache_hits_total counter",
                    f'omni_query_cache_hits_total{{service="{service}",environment="{environment}"}} {self._cache_hits_total}',
                    "# HELP omni_query_latency_ms_sum Sum of query request latencies in ms.",
                    "# TYPE omni_query_latency_ms_sum counter",
                    f'omni_query_latency_ms_sum{{service="{service}",environment="{environment}"}} {round(self._latency_sum_ms, 3)}',
                    "# HELP omni_query_latency_ms_count Count of query request latencies.",
                    "# TYPE omni_query_latency_ms_count counter",
                    f'omni_query_latency_ms_count{{service="{service}",environment="{environment}"}} {self._latency_count}',
                ]
            )

            lines.extend(
                [
                    "# HELP omni_query_errors_total Total number of API errors by code.",
                    "# TYPE omni_query_errors_total counter",
                ]
            )
            for code, count in sorted(self._error_counts.items()):
                lines.append(
                    f'omni_query_errors_total{{service="{service}",environment="{environment}",code="{code}"}} {count}'
                )

            lines.extend(
                [
                    "# HELP omni_query_stage_latency_ms_sum Sum of stage latencies in ms.",
                    "# TYPE omni_query_stage_latency_ms_sum counter",
                ]
            )
            for stage, value in sorted(self._stage_sum_ms.items()):
                lines.append(
                    f'omni_query_stage_latency_ms_sum{{service="{service}",environment="{environment}",stage="{stage}"}} {round(value, 3)}'
                )

            return "\n".join(lines) + "\n"


@dataclass(frozen=True)
class ApiError(Exception):
    code: str
    message: str
    status_code: int


class QueryEvidence(BaseModel):
    id: str = Field(min_length=1)
    text: str = Field(min_length=1)
    source: str = Field(default="unknown")
    score: float | None = None


class QueryOptions(BaseModel):
    max_statements: int = 2
    min_evidence_count: int = 1
    min_score: float | None = None
    min_avg_score: float | None = None
    supported_threshold: float = 0.55
    partial_threshold: float = 0.30
    contradiction_check: bool = True
    contradiction_penalty: float = 0.35
    use_cache: bool = True
    cache_ttl_seconds: int = 60
    rerank_enabled: bool = True
    rerank_top_n: int = 5
    rerank_min_score: float = 0.0
    rerank_deduplicate: bool = True
    rerank_dedup_mode: str = "exact"
    rerank_min_tokens: int = 4
    model_profile: str = "default"
    reranker_profile: str = "default"


class QueryRequest(BaseModel):
    question: str = Field(min_length=1)
    evidence: list[QueryEvidence]
    options: QueryOptions = Field(default_factory=QueryOptions)


def _get_trace_id(request: Request) -> str:
    trace_id = getattr(request.state, "trace_id", None)
    if isinstance(trace_id, str) and trace_id:
        return trace_id
    return str(uuid.uuid4())


def _retry(func, *, attempts: int = 2):
    last_exc: Exception | None = None
    for _ in range(attempts):
        try:
            return func()
        except Exception as exc:
            last_exc = exc
    if last_exc is not None:
        raise last_exc
    raise RuntimeError("Retry wrapper failed unexpectedly")


def _extract_api_key(request: Request) -> str | None:
    x_key = request.headers.get("x-api-key")
    if x_key:
        return x_key.strip()
    auth = request.headers.get("authorization", "")
    if auth.lower().startswith("bearer "):
        return auth[7:].strip()
    return None


def _payload_cache_key(payload: QueryRequest) -> str:
    canonical = json.dumps(payload.model_dump(mode="json"), sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _resolve_generation_target(settings, model_profile: str) -> dict[str, str | None]:
    requested = (model_profile or "default").strip().lower()
    if requested not in {"default", "captioner", "thinking"}:
        raise ApiError(
            "INVALID_REQUEST",
            "options.model_profile must be one of: default, captioner, thinking",
            400,
        )

    if settings.generator_runtime.strip().lower() != "openai-compatible":
        return {
            "profile": "scaffold",
            "endpoint": None,
            "model": None,
            "api_key": None,
        }

    active = (settings.generator_active_profile or "captioner").strip().lower()
    selected = active if requested == "default" else requested

    if selected == "thinking":
        if not settings.generator_thinking_endpoint or not settings.generator_thinking_model:
            raise ApiError(
                "MODEL_PROFILE_UNAVAILABLE",
                "Thinking profile is not configured yet; continue with captioner until download/config is complete",
                400,
            )
        return {
            "profile": "thinking",
            "endpoint": settings.generator_thinking_endpoint,
            "model": settings.generator_thinking_model,
            "api_key": settings.generator_thinking_api_key,
        }

    return {
        "profile": "captioner",
        "endpoint": settings.generator_captioner_endpoint or settings.generator_endpoint,
        "model": settings.generator_captioner_model or settings.generator_model,
        "api_key": settings.generator_captioner_api_key
        if settings.generator_captioner_api_key is not None
        else settings.generator_api_key,
    }


def _resolve_reranker_target(settings, reranker_profile: str) -> dict[str, str | None]:
    requested = (reranker_profile or "default").strip().lower()
    if requested not in {"default", "captioner", "thinking"}:
        raise ApiError(
            "INVALID_REQUEST",
            "options.reranker_profile must be one of: default, captioner, thinking",
            400,
        )

    if settings.reranker_runtime.strip().lower() != "openai-compatible":
        return {
            "profile": "scaffold",
            "endpoint": None,
            "model": None,
            "api_key": None,
        }

    active = (settings.reranker_active_profile or "captioner").strip().lower()
    selected = active if requested == "default" else requested

    if selected == "thinking":
        if not settings.reranker_thinking_endpoint or not settings.reranker_thinking_model:
            raise ApiError(
                "RERANKER_PROFILE_UNAVAILABLE",
                "Thinking reranker profile is not configured yet; continue with captioner until download/config is complete",
                400,
            )
        return {
            "profile": "thinking",
            "endpoint": settings.reranker_thinking_endpoint,
            "model": settings.reranker_thinking_model,
            "api_key": settings.reranker_thinking_api_key,
        }

    return {
        "profile": "captioner",
        "endpoint": settings.reranker_captioner_endpoint or settings.reranker_endpoint,
        "model": settings.reranker_captioner_model or settings.reranker_model,
        "api_key": settings.reranker_captioner_api_key
        if settings.reranker_captioner_api_key is not None
        else settings.reranker_api_key,
    }


def create_app() -> FastAPI:
    settings = get_settings()
    query_cache: dict[str, tuple[float, dict[str, Any]]] = {}
    metrics_store = MetricsStore()
    generation_runtime = build_generation_runtime(settings)
    reranker_runtime = build_reranker_runtime(settings)

    app = FastAPI(
        title="Omni-RAG API",
        version="0.1.0",
        docs_url="/docs" if settings.debug else None,
        redoc_url="/redoc" if settings.debug else None,
    )

    @app.middleware("http")
    async def attach_trace_id(request: Request, call_next):
        request_started = perf_counter()
        request.state.trace_id = str(uuid.uuid4())
        request.state.stage_ms = None

        if settings.api_auth_required and request.url.path not in {"/health", "/docs", "/redoc", "/openapi.json"}:
            expected = settings.api_auth_key
            provided = _extract_api_key(request)
            if not expected or not provided or provided != expected:
                return JSONResponse(
                    status_code=401,
                    content={
                        "error": {
                            "code": "UNAUTHORIZED",
                            "message": "Missing or invalid API key",
                        },
                        "trace_id": request.state.trace_id,
                    },
                )

        response = await call_next(request)
        elapsed_ms = round((perf_counter() - request_started) * 1000.0, 3)

        if request.url.path == "/query":
            cache_hit = response.headers.get("x-cache-hit", "false").lower() == "true"
            stage_ms = getattr(request.state, "stage_ms", None)
            metrics_store.observe_request(
                route="/query",
                status_code=response.status_code,
                latency_ms=elapsed_ms,
                cache_hit=cache_hit,
                stage_ms=stage_ms,
            )

        if settings.structured_logs_enabled:
            logger.info(
                json.dumps(
                    {
                        "event": "http_request",
                        "trace_id": request.state.trace_id,
                        "method": request.method,
                        "path": request.url.path,
                        "status_code": response.status_code,
                        "latency_ms": elapsed_ms,
                        "cache_hit": response.headers.get("x-cache-hit", "false"),
                    },
                    separators=(",", ":"),
                )
            )

        response.headers["x-trace-id"] = request.state.trace_id
        return response

    @app.exception_handler(ApiError)
    async def handle_api_error(request: Request, exc: ApiError):
        metrics_store.observe_error(code=exc.code)
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": {"code": exc.code, "message": exc.message},
                "trace_id": _get_trace_id(request),
            },
        )

    @app.exception_handler(Exception)
    async def handle_unexpected_error(request: Request, exc: Exception):
        metrics_store.observe_error(code="INTERNAL_ERROR")
        return JSONResponse(
            status_code=500,
            content={
                "error": {
                    "code": "INTERNAL_ERROR",
                    "message": "Unexpected pipeline failure",
                },
                "trace_id": _get_trace_id(request),
            },
        )

    @app.get("/health", tags=["system"])
    def health() -> dict[str, str | bool]:
        return {
            "status": "ok",
            "service": settings.service_name,
            "environment": settings.environment,
            "debug": settings.debug,
        }

    if settings.metrics_enabled:
        @app.get("/metrics", tags=["system"])
        def metrics() -> Response:
            return Response(
                content=metrics_store.render_prometheus(
                    service=settings.service_name,
                    environment=settings.environment,
                ),
                media_type="text/plain; version=0.0.4",
            )

    @app.post("/query", tags=["query"])
    def query(payload: QueryRequest, request: Request, response: Response) -> dict[str, Any]:
        started_at = perf_counter()
        trace_id = _get_trace_id(request)
        stage_ms: dict[str, float] = {}

        cache_key = _payload_cache_key(payload)
        cache_hit = False
        now = perf_counter()
        if payload.options.use_cache:
            cached = query_cache.get(cache_key)
            if cached is not None:
                expires_at, cached_body = cached
                if now <= expires_at:
                    body = copy.deepcopy(cached_body)
                    body["trace"]["trace_id"] = trace_id
                    body["trace"]["cache"] = {
                        "enabled": True,
                        "hit": True,
                        "ttl_seconds": payload.options.cache_ttl_seconds,
                    }
                    body["trace"]["timing_ms"] = {"total": round((perf_counter() - started_at) * 1000.0, 3)}
                    response.headers["x-cache-hit"] = "true"
                    return body
                query_cache.pop(cache_key, None)

        validation_started = perf_counter()
        if not payload.question.strip():
            raise ApiError("INVALID_REQUEST", "Question must not be empty", 400)
        if not payload.evidence:
            raise ApiError("INVALID_REQUEST", "At least one evidence item is required", 400)
        if len(payload.question) > settings.max_question_chars:
            raise ApiError("PAYLOAD_TOO_LARGE", "Question exceeds configured size limit", 413)
        if len(payload.evidence) > settings.max_evidence_items:
            raise ApiError("PAYLOAD_TOO_LARGE", "Evidence item count exceeds configured limit", 413)
        for item in payload.evidence:
            if len(item.text) > settings.max_evidence_text_chars:
                raise ApiError("PAYLOAD_TOO_LARGE", "Evidence text exceeds configured size limit", 413)
        stage_ms["validation"] = round((perf_counter() - validation_started) * 1000.0, 3)
        request.state.stage_ms = dict(stage_ms)

        evidence_map_started = perf_counter()
        evidence_items = [
            EvidenceItem(
                id=item.id,
                text=item.text,
                source=item.source,
                score=item.score,
            )
            for item in payload.evidence
        ]
        stage_ms["evidence_map"] = round((perf_counter() - evidence_map_started) * 1000.0, 3)
        request.state.stage_ms = dict(stage_ms)

        rerank_started = perf_counter()
        reranker_target = _resolve_reranker_target(settings, payload.options.reranker_profile)
        rerank_input = [
            {"chunk_id": item.id, "text": item.text, "source": item.source}
            for item in evidence_items
        ]
        rerank_used = payload.options.rerank_enabled and len(rerank_input) > 0
        if rerank_used:
            reranked = _retry(
                lambda: reranker_runtime.rerank(
                    payload.question,
                    rerank_input,
                    top_n=max(1, payload.options.rerank_top_n),
                    min_score=payload.options.rerank_min_score,
                    deduplicate=payload.options.rerank_deduplicate,
                    dedup_mode=payload.options.rerank_dedup_mode,
                    min_tokens=max(1, payload.options.rerank_min_tokens),
                    selected_endpoint=reranker_target.get("endpoint"),
                    selected_model=reranker_target.get("model"),
                    selected_api_key=reranker_target.get("api_key"),
                )
            )
            if reranked:
                evidence_items = [
                    EvidenceItem(
                        id=str(item["chunk_id"]),
                        text=str(item["text"]),
                        source=str(item.get("source", "unknown")),
                        score=float(item.get("score", 0.0)),
                    )
                    for item in reranked
                ]
        stage_ms["rerank"] = round((perf_counter() - rerank_started) * 1000.0, 3)
        request.state.stage_ms = dict(stage_ms)

        policy = EvidenceSufficiencyPolicy(
            min_evidence_count=payload.options.min_evidence_count,
            min_score=payload.options.min_score,
            min_avg_score=payload.options.min_avg_score,
        )

        generation_target = _resolve_generation_target(settings, payload.options.model_profile)

        generation_started = perf_counter()
        generation = _retry(
            lambda: generation_runtime.generate(
                payload.question,
                evidence_items,
                max_statements=payload.options.max_statements,
                sufficiency_policy=policy,
                selected_endpoint=generation_target.get("endpoint"),
                selected_model=generation_target.get("model"),
                selected_api_key=generation_target.get("api_key"),
            )
        )
        stage_ms["generation"] = round((perf_counter() - generation_started) * 1000.0, 3)
        request.state.stage_ms = dict(stage_ms)

        citation_started = perf_counter()
        coverage = analyze_citation_coverage(
            generation.answer,
            {item.id for item in evidence_items},
            require_citations=not generation.abstained,
        )
        stage_ms["citation_validation"] = round((perf_counter() - citation_started) * 1000.0, 3)
        request.state.stage_ms = dict(stage_ms)

        claim_extract_started = perf_counter()
        extracted_claims = extract_claims(generation.answer)
        claim_records = [
            ClaimRecord(
                claim_id=claim.claim_id,
                text=claim.text,
                citations=claim.citations,
                is_factual=claim.is_factual,
            )
            for claim in extracted_claims
        ]
        stage_ms["claim_extraction"] = round((perf_counter() - claim_extract_started) * 1000.0, 3)
        request.state.stage_ms = dict(stage_ms)

        claim_verify_started = perf_counter()
        support_rows = _retry(
            lambda: verify_claims(
                claim_records,
                [Evidence(id=e.id, text=e.text, source=e.source) for e in evidence_items],
                supported_threshold=payload.options.supported_threshold,
                partial_threshold=payload.options.partial_threshold,
            )
        )
        stage_ms["claim_verification"] = round((perf_counter() - claim_verify_started) * 1000.0, 3)
        request.state.stage_ms = dict(stage_ms)

        contradiction_started = perf_counter()
        contradiction_count = 0
        support_payload = []
        evidence_by_id = {e.id: e.text for e in evidence_items}
        claim_text_by_id = {c.claim_id: c.text for c in claim_records}
        for row in support_rows:
            contradiction = False
            contradiction_signals: list[str] = []
            calibrated_status = row.status
            calibrated_confidence = row.confidence
            if payload.options.contradiction_check:
                matched_texts = [evidence_by_id.get(eid, "") for eid in row.matched_evidence_ids]
                contradiction, contradiction_signals = contradiction_found(
                    claim_text_by_id.get(row.claim_id, ""),
                    [t for t in matched_texts if t],
                )
                if contradiction:
                    contradiction_count += 1
                    calibrated_confidence = max(
                        0.0,
                        row.confidence - payload.options.contradiction_penalty,
                    )
                    if row.status in {"supported", "partially_supported"}:
                        calibrated_status = "unsupported"

            support_payload.append(
                {
                    "claim_id": row.claim_id,
                    "status": row.status,
                    "confidence": row.confidence,
                    "matched_evidence_ids": row.matched_evidence_ids,
                    "note": row.note,
                    "contradiction": contradiction,
                    "contradiction_signals": contradiction_signals,
                    "calibrated_status": calibrated_status,
                    "calibrated_confidence": round(calibrated_confidence, 4),
                }
            )
        stage_ms["contradiction"] = round((perf_counter() - contradiction_started) * 1000.0, 3)
        request.state.stage_ms = dict(stage_ms)

        rejected = (not generation.abstained) and (not coverage.is_valid)
        rejection_reason = None
        if rejected:
            if coverage.invalid_citations:
                rejection_reason = f"Invalid citations found: {', '.join(coverage.invalid_citations)}"
            elif coverage.uncited_statements:
                rejection_reason = "Missing citations for one or more statements"
            else:
                rejection_reason = "Citation validation failed"

        response.headers["x-cache-hit"] = "false"

        body = {
            "answer": generation.answer,
            "reasoning": generation.reasoning,
            "abstained": generation.abstained,
            "abstain_reason": generation.abstain_reason,
            "rejected": rejected,
            "rejection_reason": rejection_reason,
            "citation_validation": {
                "is_valid": coverage.is_valid,
                "invalid_citations": coverage.invalid_citations,
                "uncited_statements": coverage.uncited_statements,
                "coverage_ratio": coverage.coverage_ratio,
            },
            "claim_verification": {
                "claim_count": len(support_payload),
                "contradiction_count": contradiction_count,
                "claims": support_payload,
            },
            "trace": {
                "trace_id": trace_id,
                "service": settings.service_name,
                "environment": settings.environment,
                "cache": {
                    "enabled": payload.options.use_cache,
                    "hit": cache_hit,
                    "ttl_seconds": payload.options.cache_ttl_seconds,
                },
                "timing_ms": {
                    **stage_ms,
                    "total": round((perf_counter() - started_at) * 1000.0, 3),
                },
                "rerank": {
                    "enabled": payload.options.rerank_enabled,
                    "used": rerank_used,
                    "top_n": payload.options.rerank_top_n,
                    "min_score": payload.options.rerank_min_score,
                    "profile": reranker_target.get("profile"),
                    "model": reranker_target.get("model"),
                },
                "generation": {
                    "profile": generation_target.get("profile"),
                    "model": generation_target.get("model"),
                },
            },
        }

        if payload.options.use_cache:
            query_cache[cache_key] = (
                perf_counter() + max(payload.options.cache_ttl_seconds, 0),
                copy.deepcopy(body),
            )

        return body

    return app


app = create_app()
