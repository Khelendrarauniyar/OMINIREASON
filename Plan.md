# Omni-RAG Plan v2 (Execution Ready)

## Quick Navigation

- Release checklist: [ReleaseChecklist.md](ReleaseChecklist.md#L1)
- Implementation tickets: [TaskBoard.md](TaskBoard.md#L9)
- Evaluation protocol: [EvaluationProtocol.md](EvaluationProtocol.md#L1)

## 1. Product Goal

Build a multimodal retrieval-augmented reasoning system that accepts text, image, audio, and video inputs and returns answers that are grounded in retrieved evidence, with a verification verdict and traceable citations.

## 2. Scope and Release Strategy

### 2.1 MVP Scope (Release R1)

- Modalities: text and image.
- Retrieval: dense retrieval with reranking.
- Output: answer, short reasoning summary, evidence list with citations, verifier verdict.
- Interface: FastAPI backend + basic Next.js UI.

### 2.2 Extended Scope (Release R2)

- Add audio and video.
- Add hybrid retrieval (dense + sparse).
- Add observability dashboard and cost controls.

### 2.3 Out of Scope (for first 8 weeks)

- Real-time streaming video reasoning.
- Multi-tenant enterprise access control.
- Full autonomous agent workflow.

## 3. Functional Requirements

1. User can upload one or more files and ask a question.
2. System converts input into normalized text artifacts.
3. System retrieves top candidate evidence from Qdrant.
4. System reranks and filters evidence.
5. Generator produces answer strictly grounded in filtered evidence.
6. Verifier labels support status and confidence.
7. API returns machine-readable trace for each response.

## 4. Non-Functional Requirements

- Reliability: 99% successful request completion in staging.
- Latency target (R1): p95 <= 12s for text/image queries.
- Cost target (R1): median per request cost <= target set during week 1 baselining.
- Security: file size limits, MIME validation, upload scanning, and request logging.
- Explainability: every answer sentence must map to at least one evidence citation or be omitted.

## 5. System Architecture

### 5.1 High-Level Pipeline

1. Input ingestion and validation.
2. Modality-specific preprocessing.
3. Query construction.
4. Embedding and retrieval from Qdrant.
5. Reranking and evidence filtering.
6. Grounded generation with citation constraints.
7. Verification (support and contradiction checks).
8. Structured response assembly.

### 5.2 Service Components

- API service (FastAPI): request orchestration.
- Preprocessor service: OCR, ASR, frame/text extraction.
- Retrieval service: embedding lookup and vector search.
- Rerank service: relevance scoring and thresholding.
- Generation service: answer and reasoning synthesis.
- Verification service: claim-evidence consistency checks.
- Frontend (Next.js): upload, prompt, result rendering.

## 6. Data and Indexing Design

### 6.1 Document Schema

```json
{
        "doc_id": "src_000123",
        "chunk_id": "src_000123_c04",
        "text": "Evaporation is the process by which liquid water becomes vapor.",
        "source": "ScienceQA",
        "modality": "text",
        "language": "en",
        "created_at": "2026-03-22T10:00:00Z",
        "metadata": {
                "topic": "physics",
                "license": "cc-by-4.0"
        }
}
```

### 6.2 Qdrant Payload Fields

- `doc_id`
- `chunk_id`
- `text`
- `source`
- `modality`
- `language`
- `score_components` (optional debug)
- `metadata` (topic, license, timestamps)

### 6.3 Chunking Policy (R1 defaults)

- Chunk size: 400 to 700 tokens.
- Overlap: 60 to 120 tokens.
- Preserve sentence boundaries where possible.
- Store source offsets for citation spans.

## 7. Model Plan

- Input understanding and generation: Qwen3-Omni.
- Embedding: Qwen3-VL embedding model.
- Reranking: Qwen3-VL reranker.
- Optional fallback generator: smaller instruction model for degraded mode.

Model selection and revisions must be tracked in a `model_registry` config with version, checkpoint, and evaluation notes.

## 8. Prompt and Guardrail Design

### 8.1 Retrieval Query Prompt

- Output only compact search query terms.
- Ban speculative terms not in user question or extracted context.

### 8.2 Generation Prompt

- Use only provided evidence chunks.
- If evidence is insufficient, return abstain message.
- Require citation markers per statement (for example `[E1]`, `[E2]`).

### 8.3 Verification Prompt

- Extract claims from answer.
- For each claim, classify: supported, partially_supported, unsupported, insufficient_evidence.
- Return contradictions and missing evidence notes.

## 9. API Contract

### 9.1 Endpoint

`POST /query`

### 9.2 Request (conceptual)

```json
{
        "question": "What causes evaporation?",
        "files": ["image_or_audio_or_video"],
        "options": {
                "top_k": 12,
                "rerank_k": 5,
                "include_reasoning": true
        }
}
```

### 9.3 Response (required)

```json
{
        "answer": "Evaporation occurs when molecules at the liquid surface gain enough energy to enter the vapor phase. [E1]",
        "reasoning": "Evidence links temperature and molecular energy to phase transition.",
        "evidence": [
                {
                        "id": "E1",
                        "chunk_id": "src_000123_c04",
                        "text": "...",
                        "source": "ScienceQA",
                        "score": 0.91
                }
        ],
        "verification": {
                "verdict": "supported",
                "confidence": 0.88,
                "claim_checks": [
                        {
                                "claim": "Evaporation requires sufficient molecular energy",
                                "status": "supported",
                                "evidence_ids": ["E1"]
                        }
                ]
        },
        "trace": {
                "top_k": 12,
                "rerank_k": 5,
                "latency_ms": 8420,
                "model_versions": {
                        "generator": "qwen3-omni-xx",
                        "embedder": "qwen3-vl-embed-xx",
                        "reranker": "qwen3-vl-rerank-xx"
                }
        }
}
```

### 9.4 Error Handling

- `400`: invalid file type, missing question, invalid options.
- `413`: file too large.
- `422`: preprocessing failed.
- `500`: internal pipeline failure with trace id.

## 10. UI Requirements

1. Upload panel with supported type hints and size limits.
2. Question box with advanced options (top_k, rerank_k).
3. Answer card with citation chips.
4. Evidence panel sorted by relevance score.
5. Verification badge with expandable claim checks.
6. Debug panel (optional in dev mode): stage latencies and model versions.

## 11. Evaluation Framework

### 11.1 Offline Evaluation Sets

- Build dataset slices: text QA, image QA, audio QA, video QA.
- Keep R1 benchmark to text + image only.
- Annotate gold evidence links for at least a representative subset.

### 11.2 Core Metrics

- Answer correctness.
- Recall@K for retrieval.
- NDCG for reranking.
- Citation precision and citation coverage.
- Hallucination rate.
- Verifier agreement with human labels.
- End-to-end latency and cost per request.

### 11.3 Metrics Targets Table (R1)

| Metric | Definition | Baseline Source | R1 Target | Gate |
| --- | --- | --- | --- | --- |
| Answer correctness | Exact/F1 or rubric score on benchmark QA | Week 2 baseline run | >= 0.72 normalized score | B |
| Retrieval Recall@10 | Fraction of queries with gold evidence in top 10 | Week 2 retrieval report | >= 0.85 | A |
| Reranking NDCG@10 | Ranking quality after reranker | Week 3 reranker report | >= 0.80 | A |
| Citation precision | Cited evidence that truly supports claim | Week 4 labeled sample | >= 0.90 | B |
| Citation coverage | Answer statements with at least one valid citation | Week 4 labeled sample | >= 0.95 | B |
| Hallucination rate | Unsupported factual claims / total factual claims | Week 4 labeled sample | <= 0.08 | B |
| Verifier agreement | Agreement with human labels on support status | Week 5 verifier eval | >= 0.85 | C |
| p95 latency (text+image) | End-to-end API latency in staging | Week 7 load test | <= 12,000 ms | D |
| Error rate | Non-4xx failed requests in staging | Week 7 load test | <= 1.0% | D |
| Median request cost | Median model and infra cost per request | Week 7 cost report | <= budget cap from week 1 | D |

### 11.4 Acceptance Gates

- Gate A (Retrieval ready): Recall@10 meets target on benchmark.
- Gate B (Generation ready): citation coverage meets target and hallucination rate below threshold.
- Gate C (Verifier ready): verifier agreement exceeds target.
- Gate D (Release ready): p95 latency and stability targets met.

## 12. 8-Week Implementation Plan with Deliverables

### Week 1: Foundations

- Environment setup, model registry, config system.
- Dataset intake and schema finalization.
- Deliverable: runnable scaffold with health checks.

### Week 2: Indexing and Retrieval Baseline

- Qdrant collections, embedding pipeline, indexing script.
- Baseline retrieval evaluation scripts.
- Deliverable: retrieval report and baseline metrics.

### Week 3: Reranking

- Reranker integration, threshold tuning.
- Deliverable: improved ranking metrics over baseline.

### Week 4: Grounded Generation

- Citation-constrained generation prompt and parser.
- Deliverable: answer + citation output and abstain logic.

### Week 5: Verification Layer

- Claim extraction, support classification, contradiction flags.
- Deliverable: verifier JSON integrated in API response.

### Week 6: Frontend

- Next.js UI for upload, QA, evidence, and verdict display.
- Deliverable: end-to-end UI against staging API.

### Week 7: Integration and Hardening

- Error handling, retries, caching, logging, trace IDs.
- Deliverable: stable integrated pipeline with observability hooks.

### Week 8: Evaluation and Release Candidate

- Full benchmark run, regression suite, and final tuning.
- Deliverable: release candidate report with go/no-go decision.

## 13. Risks and Mitigation

- Risk: weak retrieval causes downstream hallucination.
        Mitigation: gate generation on retrieval quality; enforce abstain.

- Risk: multimodal preprocessing noise (OCR/ASR errors).
        Mitigation: confidence filters, fallback prompts, modality-specific cleaning.

- Risk: latency and cost spikes.
        Mitigation: cache frequent queries, cap context windows, add model fallbacks.

- Risk: verifier false confidence.
        Mitigation: calibrate confidence and run human spot checks weekly.

## 14. Security and Compliance Checklist

- Enforce MIME and extension validation.
- Apply upload size and duration limits.
- Store minimal PII; define retention and deletion policy.
- Add access logs and request trace IDs.
- Verify dataset and model license compatibility.

## 15. Repository Layout (Target)

```text
project/
        backend/
                api/
                pipeline/
                models/
                prompts/
                retrieval/
                verification/
                eval/
        frontend/
                app/
                components/
                lib/
        scripts/
        configs/
        docs/
```

## 16. Definition of Done

1. End-to-end queries run from UI and API for text and image inputs.
2. Responses include answer, evidence citations, and verifier verdict.
3. Evaluation report is reproducible and versioned.
4. Latency and stability targets pass in staging.
5. Known limitations and failure modes are documented.

## 17. Final Summary

Omni-RAG v2 is an execution-focused plan with a staged rollout, measurable gates, explicit schemas, and risk controls to deliver grounded multimodal QA with verifiable evidence.

## 18. Task Board Summary

The detailed ticket board is maintained in `TaskBoard.md` and maps implementation work to the 8-week plan.

- Total initial tickets: 24.
- Estimated effort: 67 to 80 engineering days.
- Critical path: ingestion -> retrieval baseline -> reranking -> grounded generation -> verifier -> hardening.

## 19. Deferred Final Integration (After Core Project Completion)

This integration is intentionally scheduled last, after the current project reaches release readiness (Gate D pass) and the existing API and UI are stable.

### 19.1 Goal

Enable Gemini-like live interaction with natural voice, including realtime turn-taking and low-latency streaming responses.

### 19.2 Entry Criteria (Must Be Complete First)

- Current Omni-RAG scope (R1/R2) is completed and accepted.
- Qwen3-Omni runtime is fully integrated and stable in staging.
- Gate D targets are met (latency, error rate, and cost).
- Regression and load tests pass for current non-realtime flows.

### 19.3 Realtime Voice Scope (R3)

- Realtime transport layer (WebSocket or WebRTC) for bidirectional streaming.
- Streaming ASR pipeline for partial transcripts and endpointing.
- Streaming response pipeline for incremental text and optional audio chunks.
- TTS output for natural voice replies.
- Conversation session state, barge-in support, and interruption handling.
- Realtime observability for stream latency, drop rate, and turn completion metrics.

### 19.4 Success Targets

- Time-to-first-response target set and measured for voice turns.
- Stable multi-turn voice sessions under staging load.
- End-to-end traces for each live session with reproducible logs.

### 19.5 Execution Order

1. Complete current project scope and sign-off.
2. Freeze baseline metrics for non-realtime quality.
3. Implement R3 realtime voice integration.
4. Run dedicated realtime evaluation and hardening.
5. Promote to release only after realtime acceptance criteria pass.
