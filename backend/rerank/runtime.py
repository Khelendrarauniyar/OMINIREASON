from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

import httpx

from backend.config.settings import Settings
from backend.rerank.service import rerank_candidates


class RerankerRuntime(Protocol):
    def rerank(
        self,
        query: str,
        candidates: list[dict],
        *,
        top_n: int,
        min_score: float,
        deduplicate: bool,
        dedup_mode: str,
        min_tokens: int,
        selected_endpoint: str | None = None,
        selected_model: str | None = None,
        selected_api_key: str | None = None,
    ) -> list[dict]:
        ...


@dataclass(frozen=True)
class ScaffoldRerankerRuntime:
    def rerank(
        self,
        query: str,
        candidates: list[dict],
        *,
        top_n: int,
        min_score: float,
        deduplicate: bool,
        dedup_mode: str,
        min_tokens: int,
        selected_endpoint: str | None = None,
        selected_model: str | None = None,
        selected_api_key: str | None = None,
    ) -> list[dict]:
        ranked = rerank_candidates(
            query,
            candidates,
            top_n=top_n,
            min_score=min_score,
            deduplicate=deduplicate,
            dedup_mode=dedup_mode if dedup_mode in {"exact", "weak"} else "exact",
            min_tokens=min_tokens,
        )
        by_id = {str(item.get("chunk_id")): item for item in candidates}
        out: list[dict] = []
        for row in ranked:
            base = by_id.get(row.chunk_id, {"chunk_id": row.chunk_id, "text": "", "source": "unknown"})
            out.append(
                {
                    "chunk_id": row.chunk_id,
                    "text": str(base.get("text", "")),
                    "source": str(base.get("source", "unknown")),
                    "score": float(row.score),
                }
            )
        return out


@dataclass(frozen=True)
class OpenAICompatibleRerankerRuntime:
    base_url: str
    model: str
    api_key: str | None
    timeout_seconds: float

    def rerank(
        self,
        query: str,
        candidates: list[dict],
        *,
        top_n: int,
        min_score: float,
        deduplicate: bool,
        dedup_mode: str,
        min_tokens: int,
        selected_endpoint: str | None = None,
        selected_model: str | None = None,
        selected_api_key: str | None = None,
    ) -> list[dict]:
        endpoint = (selected_endpoint or self.base_url).strip()
        model = (selected_model or self.model).strip()
        api_key = selected_api_key if selected_api_key is not None else self.api_key

        headers = {"Content-Type": "application/json"}
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"

        prompt_lines = [
            "Score each candidate passage for relevance to the query from 0 to 1.",
            "Return strict JSON list: [{\"chunk_id\":...,\"score\":...}] sorted by score desc.",
            f"Query: {query}",
            "Candidates:",
        ]
        for item in candidates:
            prompt_lines.append(f"- id={item.get('chunk_id')} text={item.get('text','')}")

        payload = {
            "model": model,
            "messages": [
                {"role": "system", "content": "You are a reranking assistant."},
                {"role": "user", "content": "\n".join(prompt_lines)},
            ],
            "temperature": 0.0,
        }

        url = endpoint.rstrip("/") + "/chat/completions"
        with httpx.Client(timeout=self.timeout_seconds) as client:
            response = client.post(url, json=payload, headers=headers)
            response.raise_for_status()
            body = response.json()

        content = (
            body.get("choices", [{}])[0]
            .get("message", {})
            .get("content", "[]")
            .strip()
        )
        try:
            parsed = httpx.Response(200, content=content.encode("utf-8")).json()
        except Exception as exc:
            raise RuntimeError("Reranker model returned non-JSON content") from exc

        scores = {str(item.get("chunk_id")): float(item.get("score", 0.0)) for item in parsed if isinstance(item, dict)}
        merged = []
        for item in candidates:
            cid = str(item.get("chunk_id"))
            score = scores.get(cid, 0.0)
            if score < min_score:
                continue
            merged.append(
                {
                    "chunk_id": cid,
                    "text": str(item.get("text", "")),
                    "source": str(item.get("source", "unknown")),
                    "score": score,
                }
            )

        merged.sort(key=lambda row: row["score"], reverse=True)
        return merged[:top_n]


def build_reranker_runtime(settings: Settings) -> RerankerRuntime:
    mode = settings.reranker_runtime.strip().lower()
    if mode == "openai-compatible":
        base_model = settings.reranker_captioner_model or settings.reranker_model
        base_endpoint = settings.reranker_captioner_endpoint or settings.reranker_endpoint
        if not base_model:
            raise ValueError("OMNI_RERANKER_MODEL is required for openai-compatible runtime")
        if not base_endpoint:
            raise ValueError("OMNI_RERANKER_ENDPOINT is required for openai-compatible runtime")
        return OpenAICompatibleRerankerRuntime(
            base_url=base_endpoint,
            model=base_model,
            api_key=settings.reranker_captioner_api_key
            if settings.reranker_captioner_api_key is not None
            else settings.reranker_api_key,
            timeout_seconds=float(settings.reranker_timeout_seconds),
        )

    return ScaffoldRerankerRuntime()
