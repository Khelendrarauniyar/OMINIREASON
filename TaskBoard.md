# Omni-RAG Task Board (Issue-Sized, Estimated)

## Quick Navigation

- Release checklist: [ReleaseChecklist.md](ReleaseChecklist.md#L1)
- Plan targets: [Plan.md](Plan.md#L205)
- Evaluation protocol: [EvaluationProtocol.md](EvaluationProtocol.md#L1)

## Estimation Scale

- XS: 0.5 to 1 day
- S: 1 to 2 days
- M: 2 to 4 days
- L: 4 to 6 days

## Week 1: Foundations

| ID | Title | Size | Estimate (days) | Depends On | Acceptance Criteria |
| --- | --- | --- | --- | --- | --- |
| OR-001 | Initialize backend service skeleton | S | 1.5 | None | FastAPI app boots with /health endpoint and config loading. |
| OR-002 | Create model registry config | S | 1.0 | OR-001 | Registry supports generator/embedder/reranker version fields. |
| OR-003 | Define canonical document schema | S | 1.0 | OR-001 | JSON schema validated in tests for required fields. |
| OR-004 | Add environment and secret handling | S | 1.5 | OR-001 | Local and staging env configs load without hardcoded secrets. |
| OR-005 | Build dataset intake script | M | 3.0 | OR-003 | Script ingests source docs and outputs normalized records. |

## Week 2: Retrieval Baseline

| ID | Title | Size | Estimate (days) | Depends On | Acceptance Criteria |
| --- | --- | --- | --- | --- | --- |
| OR-006 | Provision Qdrant collections and payload schema | S | 1.5 | OR-003 | Collections created with expected vector dims and payload fields. |
| OR-007 | Implement chunking pipeline | M | 3.0 | OR-003, OR-005 | Chunks generated with overlap policy and source offsets. |
| OR-008 | Implement embedding + upsert pipeline | M | 3.5 | OR-006, OR-007 | Embeddings written to Qdrant with stable ids and metadata. |
| OR-009 | Build retrieval evaluation harness | M | 3.0 | OR-008 | Computes Recall@K and exports report artifacts. |

## Week 3: Reranking

| ID | Title | Size | Estimate (days) | Depends On | Acceptance Criteria |
| --- | --- | --- | --- | --- | --- |
| OR-010 | Integrate reranker inference service | M | 3.0 | OR-009 | Reranker scores candidates and returns sorted list. |
| OR-011 | Tune rerank threshold and top-N | S | 2.0 | OR-010 | NDCG@10 improves versus retrieval baseline. |
| OR-012 | Add evidence filtering and dedup logic | S | 1.5 | OR-010 | Final evidence list removes duplicates and low-signal chunks. |

## Week 4: Grounded Generation

| ID | Title | Size | Estimate (days) | Depends On | Acceptance Criteria |
| --- | --- | --- | --- | --- | --- |
| OR-013 | Implement citation-constrained generation prompt | M | 3.0 | OR-012 | Answer statements include evidence tags [E#]. |
| OR-014 | Build abstain policy for insufficient evidence | S | 1.5 | OR-013 | System returns abstain when evidence support threshold is not met. |
| OR-015 | Add citation parser and validator | S | 2.0 | OR-013 | Invalid citations are rejected and surfaced in trace. |

## Week 5: Verification

| ID | Title | Size | Estimate (days) | Depends On | Acceptance Criteria |
| --- | --- | --- | --- | --- | --- |
| OR-016 | Implement claim extraction from answer | S | 2.0 | OR-013 | Claims are extracted as structured list with ids. |
| OR-017 | Implement support-status classifier | M | 3.0 | OR-016 | Outputs supported, partially_supported, unsupported, insufficient_evidence. |
| OR-018 | Add contradiction detection and confidence calibration | M | 3.5 | OR-017 | Contradictions are flagged and confidence aligns with validation labels. |

## Week 6: Frontend

| ID | Title | Size | Estimate (days) | Depends On | Acceptance Criteria |
| --- | --- | --- | --- | --- | --- |
| OR-019 | Build upload and question UI | M | 3.0 | OR-001 | Text and image uploads submit queries successfully. |
| OR-020 | Render answer, evidence cards, and citations | M | 2.5 | OR-019, OR-013 | Evidence cards map correctly to answer citation chips. |
| OR-021 | Add verifier verdict and claim-check panel | S | 2.0 | OR-020, OR-017 | Verdict badge and claim checks are visible and consistent. |

## Week 7: Integration and Hardening

| ID | Title | Size | Estimate (days) | Depends On | Acceptance Criteria |
| --- | --- | --- | --- | --- | --- |
| OR-022 | Implement API trace ids, retries, and error contract | M | 3.0 | OR-018 | Error responses include stable codes and trace ids. |
| OR-023 | Add caching and latency instrumentation | M | 3.0 | OR-022 | Stage-level latency metrics captured and p95 visible in logs. |
| OR-024 | Run load and cost tests, produce release report | L | 5.0 | OR-023, OR-021 | Report includes p95 latency, error rate, and median request cost. |

## Week 8: Production Gaps I

| ID | Title | Size | Estimate (days) | Depends On | Acceptance Criteria |
| --- | --- | --- | --- | --- | --- |
| OR-025 | Integrate real generator model runtime | L | 5.0 | OR-013, OR-022 | /query generation path uses real model backend in staging. |
| OR-026 | Integrate model-based reranker inference | M | 3.0 | OR-010, OR-022 | Reranker path uses model inference with configurable thresholds. |
| OR-027 | Validate live Qdrant in staging | M | 3.0 | OR-006, OR-008, OR-022 | Retrieval runs against live Qdrant with schema and latency checks. |
| OR-028 | Add API auth and secret manager wiring | M | 4.0 | OR-022 | Auth enforced and secrets loaded from non-local source in staging. |

## Week 9: Production Gaps II

| ID | Title | Size | Estimate (days) | Depends On | Acceptance Criteria |
| --- | --- | --- | --- | --- | --- |
| OR-029 | Add structured logging and metrics export | M | 3.0 | OR-023 | Trace-correlated logs and latency/error metrics exported externally. |
| OR-030 | Set alerts and Gate D dashboard | S | 2.0 | OR-029 | Alert thresholds and dashboard panels active in staging. |
| OR-031 | Establish CI/CD and staging deployment | M | 4.0 | OR-024 | Automated test/build/deploy pipeline with rollback path. |
| OR-032 | Scale evaluation and calibrate verifier | L | 5.0 | OR-018, OR-024 | Larger labeled benchmark with updated calibration and final report. |

## Week 10: Deferred Final Realtime Voice Integration (Post Sign-Off)

This phase is intentionally scheduled after core project completion and Gate D pass.

| ID | Title | Size | Estimate (days) | Depends On | Acceptance Criteria |
| --- | --- | --- | --- | --- | --- |
| OR-033 | Add realtime transport layer (WebSocket/WebRTC) | L | 5.0 | OR-032 | Bidirectional streaming channel is stable for live sessions. |
| OR-034 | Implement streaming ASR and endpointing | L | 5.0 | OR-033 | Partial transcripts stream in near real-time with end-of-utterance detection. |
| OR-035 | Implement incremental response streaming | M | 3.0 | OR-033, OR-025 | Assistant responses stream token-by-token to client. |
| OR-036 | Add natural TTS voice output and barge-in | L | 5.0 | OR-034, OR-035 | Voice playback supports interruption and seamless turn handoff. |
| OR-037 | Add realtime session state and turn manager | M | 3.0 | OR-036 | Multi-turn live sessions preserve context and recover cleanly on reconnect. |
| OR-038 | Realtime load/latency eval and release gate | M | 4.0 | OR-037, OR-030 | Realtime SLA, stability, and traceability targets are met in staging. |

## Critical Path

1. OR-005 -> OR-007 -> OR-008 -> OR-009
2. OR-010 -> OR-013 -> OR-016 -> OR-017
3. OR-022 -> OR-023 -> OR-024

## Effort Summary

- Core ticket count (R1/R2 and production gaps): 32
- Core total estimate: 96.0 engineering days
- Core risk buffer recommendation: +15% to +20% (14.5 to 19.0 days)
- Core planned range with buffer: 110.5 to 115.0 engineering days
- Deferred realtime integration tickets: 6 (OR-033 to OR-038)
- Deferred realtime estimate: 25.0 engineering days (+15% to +20% buffer: 28.8 to 30.0 days)

## Prioritization Notes

1. Complete OR-009 before tuning generation prompts, since weak retrieval will contaminate downstream metrics.
2. Gate UI polishing behind OR-024 unless user testing requires earlier investment.
3. Keep audio and video backlog for R2 to protect R1 schedule confidence.
4. Start OR-033 to OR-038 only after OR-032 sign-off and Gate D acceptance.
