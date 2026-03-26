# Omni-RAG Evaluation Protocol (One Page)

## Quick Navigation

- Release checklist: [ReleaseChecklist.md](ReleaseChecklist.md#L1)
- Plan targets: [Plan.md](Plan.md#L205)
- Implementation tickets: [TaskBoard.md](TaskBoard.md#L9)

## 1. Purpose

This protocol defines how Omni-RAG is evaluated for correctness, grounding quality, verification reliability, latency, and cost. It is designed for reproducible internal testing and external review.

Primary linked tickets: OR-009, OR-011, OR-015, OR-018, OR-023, OR-024.

## 2. Evaluation Scope

- Release under test: R1 (text + image).
- System stages: retrieval, reranking, generation with citations, verification.
- Excluded in R1 scoring: audio/video performance (tracked separately as R2 backlog).

Linked tickets: OR-009, OR-010, OR-013, OR-017.

## 3. Benchmark Design

### 3.1 Dataset Splits

- Dev split: 60% (prompt and threshold tuning).
- Validation split: 20% (gate checks during development).
- Test split: 20% (final report only, no tuning).

### 3.2 Sample Composition (R1)

- Text QA: 70% of benchmark.
- Image QA: 30% of benchmark.
- Minimum recommended size: 400 examples total.

### 3.3 Gold Labels Required

Each example should include:

- Question.
- Expected answer (or acceptable answer rubric).
- Gold evidence chunk ids.
- Claim-level support labels (supported, partially_supported, unsupported, insufficient_evidence).

Linked tickets: OR-003, OR-005, OR-009, OR-016.

## 4. Annotation Rubric

### 4.1 Answer Correctness

- 1.0: fully correct and complete.
- 0.5: partially correct.
- 0.0: incorrect or missing.

### 4.2 Citation Faithfulness

- Faithful: cited evidence directly supports the claim.
- Non-faithful: citation is irrelevant, weak, or contradicts claim.

### 4.3 Hallucination

- A claim is hallucinated if it is factual and not supported by any cited or retrieved evidence.

Linked tickets: OR-013, OR-014, OR-015, OR-016.

## 5. Metrics

- Answer correctness: mean rubric score.
- Retrieval Recall@10: fraction of queries where at least one gold evidence chunk appears in top 10.
- Reranking NDCG@10: ranking quality after reranking.
- Citation precision: faithful citations / total citations.
- Citation coverage: answer claims with >=1 valid citation / total answer claims.
- Hallucination rate: unsupported factual claims / total factual claims.
- Verifier agreement: agreement between verifier labels and human labels.
- p95 latency: end-to-end response time at 95th percentile.
- Error rate: failed non-4xx requests / total requests.
- Median request cost: median model + infra cost per query.

Linked tickets: OR-009, OR-011, OR-015, OR-018, OR-023, OR-024.

## 6. Pass/Fail Gates (R1)

- Gate A (retrieval ready): Recall@10 >= 0.85 and NDCG@10 >= 0.80.
- Gate B (generation ready): citation precision >= 0.90, citation coverage >= 0.95, hallucination rate <= 0.08.
- Gate C (verifier ready): verifier agreement >= 0.85.
- Gate D (release ready): p95 latency <= 12000 ms, error rate <= 1.0%, median request cost <= approved budget cap.

Gate ownership:

- Gate A owner tickets: OR-009, OR-010, OR-011.
- Gate B owner tickets: OR-013, OR-014, OR-015.
- Gate C owner tickets: OR-016, OR-017, OR-018.
- Gate D owner tickets: OR-022, OR-023, OR-024.

## 7. Test Procedure

1. Freeze model versions, prompt versions, and index snapshot.
2. Run retrieval-only evaluation and store metrics/artifacts.
3. Run full pipeline evaluation on validation split.
4. Tune only on dev split; do not tune on test split.
5. Run final test split once for release candidate.
6. Record seeds, commit hashes, model ids, and config files.

Procedure responsibility mapping:

- Steps 1 to 2: OR-002, OR-008, OR-009.
- Steps 3 to 4: OR-010, OR-013, OR-017.
- Steps 5 to 6: OR-018, OR-023, OR-024.

## 8. Reporting Template

Each report must include:

- Date and release id.
- Dataset version and split sizes.
- Model and prompt versions.
- Metrics table vs targets.
- Failure analysis: top 10 failure patterns.
- Cost and latency summary.
- Gate status: pass/fail per gate.

Linked ticket: OR-024.

## 9. Required Artifacts

- Raw prediction JSONL.
- Evidence retrieval logs (top-k lists).
- Verifier outputs per claim.
- Aggregated metrics CSV.
- Final markdown report.

Artifact-producing tickets:

- Retrieval logs and metrics CSV: OR-009, OR-011.
- Prediction JSONL and citation validation outputs: OR-015.
- Verifier per-claim outputs: OR-017, OR-018.
- Latency and cost summaries: OR-023, OR-024.

## 10. Reproducibility Checklist

- Fixed random seed.
- Locked dependency versions.
- Immutable dataset snapshot id.
- Stored Qdrant collection snapshot/version.
- Script command lines captured in report appendix.

Linked tickets: OR-002, OR-004, OR-022, OR-024.

## 11. Ticket Traceability Matrix

| Evaluation Area | Primary Tickets | Done Signal |
| --- | --- | --- |
| Retrieval quality | OR-009, OR-010, OR-011 | Gate A passes on validation benchmark |
| Grounded generation quality | OR-013, OR-014, OR-015 | Gate B passes with citation and hallucination targets |
| Verifier reliability | OR-016, OR-017, OR-018 | Gate C passes on labeled claim set |
| Operational readiness | OR-022, OR-023, OR-024 | Gate D passes under staging load |
| Reproducibility and reporting | OR-002, OR-004, OR-024 | Complete report package with versioned artifacts |
