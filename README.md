# Omni-RAG Workspace

## Week 1 Scaffold

This repository currently includes the initial backend scaffold for OR-001 through OR-005:

- FastAPI service with `GET /health`
- Environment-driven settings loader
- Model registry configuration
- Canonical document schema
- Dataset intake/normalization script
- Basic tests for schema and health endpoint

Week 2 retrieval baseline scaffold is also included:

- Qdrant collection provisioning script
- Chunking pipeline for normalized records
- Deterministic embedding and Qdrant indexing script
- Retrieval evaluation harness (Recall@K and NDCG@K)

## Quickstart

```powershell
py -3.10 -m venv .venv310
.\.venv310\Scripts\Activate.ps1
pip install -r requirements.txt
```

Environment:

```powershell
Copy-Item .env.example .env
```

Run API:

```powershell
.\.venv310\Scripts\python.exe -m uvicorn backend.api.main:app --host 127.0.0.1 --port 8000 --reload
```

Run frontend (zero-dependency static UI):

```powershell
.\.venv310\Scripts\python.exe -m http.server 5173 --directory frontend
```

Open:

```text
http://127.0.0.1:5173
```

Generator runtime modes:

- `OMNI_GENERATOR_RUNTIME=scaffold` uses local template generation (default).
- `OMNI_GENERATOR_RUNTIME=openai-compatible` uses `OMNI_GENERATOR_ENDPOINT` + `OMNI_GENERATOR_MODEL`.

OpenAI-compatible mode expects a `POST /chat/completions` endpoint on the configured base URL.

Reranker runtime modes:

- `OMNI_RERANKER_RUNTIME=scaffold` uses lexical reranking.
- `OMNI_RERANKER_RUNTIME=openai-compatible` uses `OMNI_RERANKER_ENDPOINT` + `OMNI_RERANKER_MODEL`.

When enabled in `/query` options, evidence is reranked before generation and verification.

API security and payload boundaries (OR-028):

- `OMNI_API_AUTH_REQUIRED=true` enforces API key auth on all non-doc/health endpoints.
- `OMNI_API_AUTH_KEY=<secret>` sets the expected incoming key value.
- Send the key in `x-api-key` or `Authorization: Bearer <secret>`.
- `OMNI_MAX_QUESTION_CHARS`, `OMNI_MAX_EVIDENCE_ITEMS`, and `OMNI_MAX_EVIDENCE_TEXT_CHARS` cap request payload size.
- `OMNI_SECRETS_FILE` can point to a JSON file for non-local secret injection.
- `OMNI_REDACT_PII_LOGS=true` keeps request content out of structured logs.
- `OMNI_LOG_RETENTION_DAYS` sets retention policy metadata for operations.

Observability export (OR-029):

- `OMNI_METRICS_ENABLED=true` exposes `GET /metrics` in Prometheus text format.
- `OMNI_STRUCTURED_LOGS_ENABLED=true` emits JSON request logs containing `trace_id`, route, status, latency, and cache hit metadata.

Run tests:

```powershell
.\.venv310\Scripts\python.exe -m pytest -q
```

Normalize dataset:

```powershell
.\.venv310\Scripts\python.exe scripts/intake_dataset.py --input data/input.jsonl --output data/normalized.jsonl
```

Chunk normalized records:

```powershell
.\.venv310\Scripts\python.exe scripts/chunk_records.py --input data/normalized.jsonl --output data/chunks.jsonl --chunk-size 500 --overlap 100
```

Provision Qdrant collection:

```powershell
.\.venv310\Scripts\python.exe scripts/provision_qdrant.py
```

Index chunks into Qdrant:

```powershell
.\.venv310\Scripts\python.exe scripts/index_qdrant.py --input data/chunks.jsonl
```

Evaluate retrieval predictions (JSONL containing `predicted` and `gold` lists):

```powershell
.\.venv310\Scripts\python.exe scripts/evaluate_retrieval.py --predictions data/retrieval_predictions.jsonl --k 10 --out-csv reports/retrieval_metrics.csv
```

Rerank top candidates (Week 3 scaffold):

```powershell
.\.venv310\Scripts\python.exe scripts/rerank_candidates.py --input data/sample/rerank_input.jsonl --output reports/rerank_output.jsonl --top-n 3
```

Tune reranker hyperparameters and export sweep report:

```powershell
.\.venv310\Scripts\python.exe scripts/tune_reranker.py --input data/sample/rerank_benchmark.jsonl --out-csv reports/rerank_tuning.csv --top-n-values 3,5,10 --min-score-values 0.0,0.1,0.2 --k 10
```

Compare reranker quality before and after filtering/dedup:

```powershell
.\.venv310\Scripts\python.exe scripts/compare_rerank_filtering.py --input data/sample/rerank_benchmark.jsonl --out-csv reports/rerank_filtering_comparison.csv --top-n 5 --min-score 0.0 --min-tokens 4 --k 10
```

Run the same comparison on a noisier benchmark to stress filtering:

```powershell
.\.venv310\Scripts\python.exe scripts/compare_rerank_filtering.py --input data/sample/rerank_benchmark_noisy.jsonl --out-csv reports/rerank_filtering_comparison_noisy.csv --top-n 3 --min-score 0.0 --min-tokens 4 --k 3
```

Validate live Qdrant runtime connectivity and collection schema (OR-027):

```powershell
.\.venv310\Scripts\python.exe scripts/validate_qdrant_runtime.py --url http://localhost:6333 --collection omni_rag_chunks --vector-size 256 --retries 3 --backoff-seconds 0.5 --out-json reports/qdrant_runtime_validation.json
```

Generate citation-constrained answer from evidence (Week 4 scaffold):

```powershell
.\.venv310\Scripts\python.exe scripts/generate_answer.py --input data/sample/generation_input.json --output reports/generated_answer.json --max-statements 2
```

Force abstain using evidence sufficiency thresholds (OR-014):

```powershell
.\.venv310\Scripts\python.exe scripts/generate_answer.py --input data/sample/generation_input_low_conf.json --output reports/generated_answer_abstain.json --max-statements 2 --min-evidence-count 1 --min-score 0.5 --min-avg-score 0.3
```

Generate answer with statement-level citation trace and rejection flags (OR-015):

```powershell
.\.venv310\Scripts\python.exe scripts/generate_answer.py --input data/sample/generation_input_invalid_cite.json --output reports/generated_answer_trace.json --max-statements 2 --min-evidence-count 1
```

Extract structured claims with ids for verifier input (OR-016):

```powershell
.\.venv310\Scripts\python.exe scripts/extract_claims.py --input data/sample/claim_extraction_input.json --output reports/claims.json
```

Classify claim support status against evidence (OR-017):

```powershell
.\.venv310\Scripts\python.exe scripts/verify_claims.py --claims reports/claims.json --evidence data/sample/verify_evidence_input.json --output reports/claim_support.json --supported-threshold 0.55 --partial-threshold 0.30
```

Enable contradiction detection with confidence penalty (OR-018):

```powershell
.\.venv310\Scripts\python.exe scripts/verify_claims.py --claims reports/claims.json --evidence data/sample/verify_evidence_input.json --output reports/claim_support_contradiction.json --supported-threshold 0.55 --partial-threshold 0.30 --enable-contradiction-check --contradiction-penalty 0.35
```

Generate verifier confidence calibration report (OR-018):

```powershell
.\.venv310\Scripts\python.exe scripts/report_verifier_calibration.py --input data/sample/verifier_calibration_labels.jsonl --output reports/verifier_calibration_report.json --bins 5
```

Query API endpoint with trace id and stable error contract (OR-022):

```powershell
# Start API
.\.venv310\Scripts\python.exe -m uvicorn backend.api.main:app --host 127.0.0.1 --port 8000 --reload

# Example request in PowerShell
$body = @{
	question = "What causes evaporation at the liquid surface?"
	evidence = @(
		@{ id = "E1"; text = "Evaporation happens when molecules at a liquid surface gain enough energy to escape into vapor."; source = "ScienceQA"; score = 0.91 },
		@{ id = "E2"; text = "Wind can increase evaporation by removing humid air near the liquid surface."; source = "ScienceQA"; score = 0.86 }
	)
	options = @{ max_statements = 2; min_evidence_count = 1; contradiction_check = $true }
} | ConvertTo-Json -Depth 5

Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/query -ContentType "application/json" -Body $body
```

Authenticated query request:

```powershell
$headers = @{ "x-api-key" = "<your-secret>" }
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/query -Headers $headers -ContentType "application/json" -Body $body
```

Fetch exported metrics:

```powershell
Invoke-RestMethod -Method Get -Uri http://127.0.0.1:8000/metrics
```

Observability artifacts for staging (OR-030 prep):

- Prometheus alert rules: [observability/alerts/omni_rules.yml](observability/alerts/omni_rules.yml)
- Grafana dashboard template: [observability/dashboards/gate_d_dashboard.json](observability/dashboards/gate_d_dashboard.json)
- Stack runbook: [observability/README.md](observability/README.md)

Start observability stack (Prometheus + Grafana):

```powershell
docker compose -f observability/docker-compose.observability.yml up -d
```

CI/CD and staging deployment scaffolding (OR-031):

- Workflow: [.github/workflows/ci-cd.yml](.github/workflows/ci-cd.yml)
- Container build: [Dockerfile](Dockerfile)
- Staging runbook: [deploy/staging/README.md](deploy/staging/README.md)
- Staging compose stack: [deploy/staging/docker-compose.staging.yml](deploy/staging/docker-compose.staging.yml)
- Secrets template: [deploy/staging/secrets.template.json](deploy/staging/secrets.template.json)

Response trace includes:

- `trace.trace_id` for request tracking
- `trace.timing_ms` with stage-level latency and total latency
- `trace.cache` with enabled/hit/ttl metadata
- `x-cache-hit` response header for quick cache checks

Run release-style benchmark and generate summary artifacts (OR-024):

```powershell
.\.venv310\Scripts\python.exe scripts/run_release_benchmark.py --cases data/sample/release_benchmark_cases.jsonl --runs-per-case 5 --out-json reports/release_benchmark_report.json --out-md reports/release_benchmark_summary.md --input-rate 0.0002 --output-rate 0.0006
```

Validate Gate D thresholds from a benchmark report:

```powershell
.\.venv310\Scripts\python.exe scripts/check_gate_d.py --report reports/release_benchmark_report.json --max-p95-ms 12000 --max-error-rate 0.01 --max-median-cost 0.02
```

Run scaled evaluation and verifier recalibration refresh (OR-032):

```powershell
.\.venv310\Scripts\python.exe scripts/run_scaled_evaluation.py --calibration-input data/sample/verifier_calibration_labels.jsonl --cases-input data/sample/release_benchmark_cases.jsonl --expanded-calibration-out data/sample/verifier_calibration_labels_expanded.jsonl --expanded-cases-out data/sample/release_benchmark_cases_expanded.jsonl --report-json reports/scaled_evaluation_report.json --report-md reports/scaled_evaluation_summary.md --target-calibration-size 120 --target-case-size 30 --runs-per-case 2 --median-cost-cap 0.02
```

Run hosted-staging preflight checks and generate readiness artifacts:

```powershell
.\.venv310\Scripts\python.exe scripts/staging_preflight.py --out-json reports/staging_preflight_report.json --out-md reports/staging_preflight_report.md --warn-only
```

Run hosted-staging smoke tests against deployed API:

```powershell
.\.venv310\Scripts\python.exe scripts/staging_smoke.py --base-url http://127.0.0.1:8000 --api-key <your-api-key> --out-json reports/staging_smoke_report.json --out-md reports/staging_smoke_report.md --warn-only
```