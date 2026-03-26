# Omni-RAG Production Gap Closure Checklist

## Purpose

This checklist captures the remaining work to move from the current MVP scaffold to production-ready deployment.

## Current Baseline

- Core pipeline scaffold exists and is tested.
- API orchestration, trace ids, cache metadata, and benchmark reporting are in place.
- Local benchmark artifacts and module-level tests are passing.

References:
- [Plan.md](Plan.md#L1)
- [TaskBoard.md](TaskBoard.md#L1)
- [EvaluationProtocol.md](EvaluationProtocol.md#L1)
- [ReleaseChecklist.md](ReleaseChecklist.md#L1)
- [TicketStatus.md](TicketStatus.md#L1)

## Ticket Mapping

| Workstream | Existing Coverage | New Coverage |
| --- | --- | --- |
| Real model serving integration | OR-013, OR-017, OR-022 | OR-025, OR-026 |
| Real Qdrant runtime validation | OR-006, OR-008, OR-009 | OR-027 |
| Security and access controls | OR-004, OR-022 | OR-028 |
| Observability and alerting | OR-022, OR-023, OR-024 | OR-029, OR-030 |
| CI/CD and deployment | OR-024 | OR-031 |
| Dataset and evaluation scale-up | OR-009, OR-018, OR-024 | OR-032 |
| Frontend integration readiness | OR-019, OR-020, OR-021 | (covered by OR-019 to OR-021, expand as needed) |

## Remaining Workstreams

### 1. Real Model Serving Integration

Status: Not started
Estimate: 4 to 7 days

Checklist:
- [ ] Replace scaffold generation with real model endpoint or local runtime.
- [ ] Replace lexical reranker with model-based reranker inference.
- [ ] Add model timeout, retry, and fallback policy.
- [ ] Record model version/commit in every query trace.

Acceptance:
- [ ] End-to-end requests use real model outputs in staging.
- [ ] Benchmark run completes without scaffold-only paths.

### 2. Real Qdrant Runtime Validation

Status: Partially started
Estimate: 2 to 4 days

Checklist:
- [ ] Run provisioning and indexing scripts against a live Qdrant instance.
- [ ] Validate collection schema, vector dimensions, and payload filters.
- [ ] Add connection failure and backoff handling.
- [ ] Capture retrieval latency from live Qdrant in benchmark report.

Acceptance:
- [ ] Retrieval + reranking metrics generated from live vector store.

### 3. Security and Access Controls

Status: Completed (staging-ready)
Estimate: 3 to 5 days

Checklist:
- [x] Add API authentication (token or key-based).
- [x] Validate and limit upload sizes and MIME types at API boundary.
- [x] Add secret management for staging/production.
- [x] Add PII-safe logging policy and retention limits.

Acceptance:
- [x] Security controls and secret loading path are implemented in code and runbooks.
- [ ] Security review checklist passes with no high-severity blockers in hosted staging.

### 4. Observability and Alerting

Status: Completed (staging-ready)
Estimate: 3 to 5 days

Checklist:
- [x] Export structured logs with trace_id correlation.
- [x] Emit metrics for p50/p95 latency, error rates, cache hit rate.
- [x] Add alert thresholds for error spikes and latency regressions.
- [x] Add dashboard for Gate D tracking.

Acceptance:
- [x] Live dashboard template, alert rules, and local stack wiring are in place.
- [ ] Live dashboard reflects real-time service health and latency in hosted staging.

### 5. CI/CD and Deployment

Status: Completed (staging-ready)
Estimate: 2 to 4 days

Checklist:
- [x] Add CI pipeline for tests, linting, and artifact generation.
- [x] Add containerization and environment-specific config.
- [x] Add staging deployment workflow and rollback steps.
- [x] Gate deploys on test pass and benchmark baseline checks.

Acceptance:
- [x] One-command or one-pipeline deploy path is implemented.
- [ ] Hosted staging deploy succeeds with configured infra secrets.

### 6. Dataset and Evaluation Scale-Up

Status: Completed (staging-ready)
Estimate: 4 to 6 days

Checklist:
- [x] Expand benchmark size with realistic noisy and hard cases.
- [x] Add support-status validation sample expansion for verifier.
- [x] Recompute calibration on larger sample.
- [x] Produce final evaluation report aligned to gate targets.

Acceptance:
- [x] Gate D metrics are computed on expanded benchmark data with refreshed calibration summary.
- [ ] Gate A through Gate D metrics are computed on hosted production-like staging data.

### 7. Frontend Integration Readiness

Status: Not started
Estimate: 3 to 5 days

Checklist:
- [ ] Connect frontend request flow to live query API.
- [ ] Render citation trace, claim statuses, and contradiction flags.
- [ ] Add user-facing error states with trace_id exposure.
- [ ] Validate mobile and desktop behavior.

Acceptance:
- [ ] End-to-end UI path works against staging API without manual patching.

## Priority Order

1. Real model serving integration
2. Real Qdrant runtime validation
3. Dataset and evaluation scale-up
4. Security and access controls
5. Observability and alerting
6. CI/CD and deployment
7. Frontend integration readiness

## Estimated Remaining Effort

- Best case: 29 days
- Typical case: 36 days
- Conservative case: 44 days

## Production Go Criteria

All must be true:
- [ ] Real model + real vector store path is active in staging.
- [ ] Gate A, B, C, D pass on agreed benchmark set.
- [ ] Error rate and latency alerts are active.
- [ ] Security checklist has no unresolved high-severity issues.
- [ ] Release checklist sign-off completed.

## Execution Notes

- Re-run benchmark after each major workstream completion.
- Keep artifacts in reports folder with dated filenames.
- Do not change gate thresholds mid-cycle without explicit approval.
- Use [reports/staging_preflight_report.json](reports/staging_preflight_report.json#L1) and [reports/staging_preflight_report.md](reports/staging_preflight_report.md#L1) as hosted-staging readiness evidence before release sign-off.
- Use [reports/staging_smoke_report.json](reports/staging_smoke_report.json#L1) and [reports/staging_smoke_report.md](reports/staging_smoke_report.md#L1) to validate post-deploy API health, auth, metrics, and query behavior.
