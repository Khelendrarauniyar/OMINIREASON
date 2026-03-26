# Qwen3-Omni + OmniReason Complete Guide

This single file includes:
1. Qwen3-Omni model description.
2. All install and download commands (ModelScope and Hugging Face).
3. Resume/recovery behavior when internet drops.
4. Exact local run commands for OmniReason.
5. How OmniReason was developed end-to-end (OR-001 to OR-032).

## 1) Qwen3-Omni Model Description

### Model family
- Qwen3-Omni is a large multimodal model family from Qwen.
- The variants you selected are:
  - Qwen/Qwen3-Omni-30B-A3B-Instruct
  - Qwen/Qwen3-Omni-30B-A3B-Thinking
  - Qwen/Qwen3-Omni-30B-A3B-Captioner

### Practical role of each variant
- Instruct: Best default for assistant-style generation and API answers.
- Thinking: Better suited for deeper reasoning pipelines.
- Captioner: Optimized for image captioning/multimodal caption tasks.

### Storage and runtime expectations
- Each checkpoint is very large (multi-shard safetensors).
- Full set of 3 variants can require about 90 GB+ of disk.
- vLLM runtime typically requires strong GPU resources for smooth serving.

## 2) Download Sources and Commands

### A) ModelScope (recommended for speed/stability in many regions)

Install:
```powershell
.\.venv310\Scripts\python.exe -m pip install -U modelscope
```

Download commands:
```powershell
modelscope download --model Qwen/Qwen3-Omni-30B-A3B-Instruct --local_dir ./data/models/Qwen3-Omni-30B-A3B-Instruct
modelscope download --model Qwen/Qwen3-Omni-30B-A3B-Thinking --local_dir ./data/models/Qwen3-Omni-30B-A3B-Thinking
modelscope download --model Qwen/Qwen3-Omni-30B-A3B-Captioner --local_dir ./data/models/Qwen3-Omni-30B-A3B-Captioner
```

### B) Hugging Face

Install CLI:
```powershell
.\.venv310\Scripts\python.exe -m pip install -U "huggingface_hub[cli]"
```

Optional login (recommended for better limits):
```powershell
huggingface-cli login
```

Download commands:
```powershell
huggingface-cli download Qwen/Qwen3-Omni-30B-A3B-Instruct --local-dir ./data/models/Qwen3-Omni-30B-A3B-Instruct
huggingface-cli download Qwen/Qwen3-Omni-30B-A3B-Thinking --local-dir ./data/models/Qwen3-Omni-30B-A3B-Thinking
huggingface-cli download Qwen/Qwen3-Omni-30B-A3B-Captioner --local-dir ./data/models/Qwen3-Omni-30B-A3B-Captioner
```

## 3) Resume Behavior if Internet Stops

Yes, downloads resume from partial progress if you rerun the same command.

Resume rules:
1. Keep the same model id.
2. Keep the same local directory path.
3. Do not delete partial files/cache folders.
4. Rerun the same command/script after internet returns.

If one shard is corrupted, only that shard is re-fetched in most cases.

## 4) Monitor Download Progress

### Check total downloaded size
```powershell
$dir = "data/models"
"{0:N2} GB" -f ((Get-ChildItem -Recurse $dir -File | Measure-Object Length -Sum).Sum / 1GB)
```

### Check a specific model folder
```powershell
$dir = "data/models/Qwen3-Omni-30B-A3B-Instruct"
(Get-ChildItem -Recurse $dir -File).Count
"{0:N2} GB" -f ((Get-ChildItem -Recurse $dir -File | Measure-Object Length -Sum).Sum / 1GB)
```

## 5) Run the Model Locally with vLLM

### Install runtime
```powershell
.\.venv310\Scripts\python.exe -m pip install vllm torch
```

### Start OpenAI-compatible endpoint
```powershell
.\.venv310\Scripts\python.exe -m vllm.entrypoints.openai.api_server `
  --model data/models/Qwen3-Omni-30B-A3B-Instruct `
  --port 8001 `
  --tensor-parallel-size 1
```

### Verify model endpoint
```powershell
curl http://localhost:8001/v1/models
```

## 6) OmniReason .env for Local Model Serving

Use this in .env:
```env
OMNI_ENV=staging
OMNI_HOST=0.0.0.0
OMNI_PORT=8000

OMNI_API_AUTH_REQUIRED=true
OMNI_API_AUTH_KEY=local-staging-secret

OMNI_GENERATOR_RUNTIME=openai-compatible
OMNI_GENERATOR_ENDPOINT=http://localhost:8001/v1
OMNI_GENERATOR_MODEL=Qwen/Qwen3-Omni-30B-A3B-Instruct

OMNI_RERANKER_RUNTIME=openai-compatible
OMNI_RERANKER_ENDPOINT=http://localhost:8001/v1
OMNI_RERANKER_MODEL=Qwen/Qwen3-Omni-30B-A3B-Instruct

OMNI_QDRANT_URL=http://localhost:6333
OMNI_QDRANT_API_KEY=local-dev-key

OMNI_METRICS_ENABLED=true
OMNI_STRUCTURED_LOGS_ENABLED=true
OMNI_REDACT_PII_LOGS=true
OMNI_LOG_RETENTION_DAYS=30
```

## 7) Start OmniReason Stack (Local)

### One-click command (recommended)
```powershell
.\scripts\run_local_stack_and_smoke.ps1
```

Options:
```powershell
# Stop API after smoke run
.\scripts\run_local_stack_and_smoke.ps1 -StopApiAfterSmoke

# Custom API key and output files
.\scripts\run_local_stack_and_smoke.ps1 `
  -ApiKey "local-staging-secret" `
  -OutJson "reports/staging_smoke_report_local.json" `
  -OutMd "reports/staging_smoke_report_local.md"
```

### 1. Start observability
```powershell
docker compose -f observability/docker-compose.observability.yml up -d
```

### 2. Start API
```powershell
.\.venv310\Scripts\python.exe -m uvicorn backend.api.main:app --host 127.0.0.1 --port 8000
```

### 3. Run smoke test
```powershell
.\.venv310\Scripts\python.exe scripts/staging_smoke.py `
  --base-url http://127.0.0.1:8000 `
  --api-key local-staging-secret `
  --out-json reports/staging_smoke_report_local.json `
  --out-md reports/staging_smoke_report_local.md
```

### 4. Run scaled evaluation
```powershell
.\.venv310\Scripts\python.exe scripts/run_scaled_evaluation.py `
  --calibration-input data/sample/verifier_calibration_labels.jsonl `
  --cases-input data/sample/release_benchmark_cases.jsonl `
  --expanded-calibration-out data/sample/verifier_calibration_labels_local.jsonl `
  --expanded-cases-out data/sample/release_benchmark_cases_local.jsonl `
  --report-json reports/scaled_evaluation_local.json `
  --report-md reports/scaled_evaluation_local_summary.md `
  --target-calibration-size 120 `
  --target-case-size 30 `
  --runs-per-case 2
```

### 5. Check Gate D
```powershell
.\.venv310\Scripts\python.exe scripts/check_gate_d.py --report reports/scaled_evaluation_local.json
```

### 6. Run local model preflight
```powershell
.\.venv310\Scripts\python.exe scripts/preflight_local_model_runtime.py \
  --model-dir data/models/Qwen3-Omni-30B-A3B-Instruct \
  --expected-model Qwen/Qwen3-Omni-30B-A3B-Instruct \
  --vllm-url http://127.0.0.1:8001 \
  --out-json reports/local_model_preflight.json \
  --out-md reports/local_model_preflight.md
```

## 8) How OmniReason Was Developed (Project Summary)

The project is completed through OR-001 to OR-032, with the following progression:

### Foundation (OR-001 to OR-005)
- FastAPI service skeleton and health endpoint.
- Model registry configuration.
- Canonical schema and validation.
- Environment and secret handling.
- Dataset intake and normalization scripts.

### Retrieval and reranking (OR-006 to OR-012)
- Qdrant collection provisioning and schema checks.
- Chunking pipeline with overlap policy.
- Embedding and upsert/index pipeline.
- Retrieval evaluation metrics (Recall@K, NDCG).
- Reranker service, threshold tuning, filtering, and dedup.

### Grounded generation and verification (OR-013 to OR-018)
- Citation-constrained answer generation.
- Abstain policy for insufficient evidence.
- Citation parser/validator.
- Claim extraction.
- Support-status classification.
- Contradiction checks and confidence calibration.

### Integration and hardening (OR-019 to OR-024)
- Frontend readiness tickets scaffolded.
- API trace ids, retries, stable error contracts.
- Caching and latency instrumentation.
- Load/cost benchmark reporting.

### Production-gap closure (OR-025 to OR-032)
- Real model runtime integration path.
- Model-based reranker runtime integration path.
- Live Qdrant runtime validation.
- API auth and secret-manager wiring.
- Structured logging and Prometheus metrics export.
- Prometheus/Grafana alerting and Gate D dashboard.
- CI/CD workflow, containerization, staging deployment, rollback.
- Scaled evaluation and recalibration workflow.

### Current status
- Ticket completion: 32/32 complete.
- Local test status: all tests passing.
- Local smoke validation: health/metrics/query checks passing.
- Hosted deployment dependency: only external infra secrets/host needed.

## 9) Key Project Files

- Core API: backend/api/main.py
- Settings: backend/config/settings.py
- Tests: backend/tests/
- CI/CD: .github/workflows/ci-cd.yml
- Staging deploy: deploy/staging/docker-compose.staging.yml
- Observability: observability/docker-compose.observability.yml
- Bench/Eval scripts: scripts/run_scaled_evaluation.py, scripts/check_gate_d.py, scripts/staging_smoke.py

## 10) Recommended Practical Path

1. Keep ModelScope download running until Instruct finishes.
2. Start with Instruct only for first full validation cycle.
3. Bring up vLLM + API + observability and run smoke.
4. Run scaled evaluation and Gate D report.
5. Add Thinking/Captioner later if needed for task quality improvements.
