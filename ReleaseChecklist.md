# Omni-RAG Release Checklist (Go/No-Go)

## Quick Navigation

- Plan targets: [Plan.md](Plan.md#L205)
- Implementation tickets: [TaskBoard.md](TaskBoard.md#L9)
- Evaluation protocol: [EvaluationProtocol.md](EvaluationProtocol.md#L1)
- Traceability matrix: [EvaluationProtocol.md](EvaluationProtocol.md#L104)

## 1. Release Metadata

- Release ID:
- Date:
- Commit/Tag:
- Environment:
- Evaluator:
- Approver:

## 2. Gate Summary

| Gate | Area | Status (Pass/Fail) | Owner Tickets | Evidence Artifact | Notes |
| --- | --- | --- | --- | --- | --- |
| Gate A | Retrieval quality |  | OR-009, OR-010, OR-011 | Retrieval report + metrics CSV |  |
| Gate B | Grounded generation quality |  | OR-013, OR-014, OR-015 | Citation/hallucination report |  |
| Gate C | Verifier reliability |  | OR-016, OR-017, OR-018 | Verifier agreement report |  |
| Gate D | Operational readiness |  | OR-022, OR-023, OR-024 | Load, latency, and cost report |  |

## 3. Required Threshold Checks

### Gate A: Retrieval Ready

- [ ] Recall@10 >= 0.85
- [ ] NDCG@10 >= 0.80

### Gate B: Generation Ready

- [ ] Citation precision >= 0.90
- [ ] Citation coverage >= 0.95
- [ ] Hallucination rate <= 0.08

### Gate C: Verifier Ready

- [ ] Verifier agreement >= 0.85

### Gate D: Release Ready

- [ ] p95 latency <= 12000 ms
- [ ] Error rate <= 1.0%
- [ ] Median request cost <= approved budget cap

## 4. Data and Reproducibility Checks

- [ ] Dataset snapshot id recorded.
- [ ] Qdrant collection snapshot/version recorded.
- [ ] Model versions (generator/embedder/reranker) recorded.
- [ ] Prompt versions recorded.
- [ ] Random seed and config file hash recorded.
- [ ] Command lines used for evaluation captured.

## 5. Risk Review (Must Be Addressed)

- [ ] No unresolved critical retrieval failure mode.
- [ ] No unresolved high-severity citation-faithfulness issue.
- [ ] No unresolved verifier contradiction bug.
- [ ] No unresolved p95 latency regression.
- [ ] No unresolved security/compliance blocker.

## 6. Artifact Bundle (Attach or Link)

- [ ] Raw predictions JSONL
- [ ] Retrieval top-k logs
- [ ] Verifier per-claim outputs
- [ ] Aggregated metrics CSV
- [ ] Final evaluation markdown report
- [ ] Cost and latency summary

## 7. Sign-Off

- Engineering Lead: ____________________ Date: __________
- ML Lead: ____________________________ Date: __________
- Product Owner: ______________________ Date: __________

Final Decision:

- [ ] GO
- [ ] NO-GO

## 8. Post-Decision Actions

If GO:

- [ ] Tag release and archive artifacts.
- [ ] Publish release notes and known limitations.
- [ ] Schedule post-release monitoring window.

If NO-GO:

- [ ] Open blocking issues with owners and due dates.
- [ ] Re-run only failed gate evaluations after fixes.
- [ ] Schedule next go/no-go review date.
