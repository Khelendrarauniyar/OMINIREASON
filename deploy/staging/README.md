# Staging Deployment Runbook

This directory contains OR-031 deployment scaffolding.

## Files

- `docker-compose.staging.yml`: baseline staging stack (API + Qdrant)
- `rollback.ps1`: rollback helper for API service
- `secrets.template.json`: template for secret injection file mounted outside source control

## Prerequisites

- Docker Engine / Docker Desktop
- Runtime secrets provided as environment variables:
  - `OMNI_GENERATOR_ENDPOINT`
  - `OMNI_GENERATOR_API_KEY`
  - `OMNI_GENERATOR_MODEL`
  - `OMNI_RERANKER_ENDPOINT`
  - `OMNI_RERANKER_API_KEY`
  - `OMNI_RERANKER_MODEL`
  - `OMNI_API_AUTH_KEY`

GitHub Actions secrets for remote deployment:

- `STAGING_HOST`
- `STAGING_USER`
- `STAGING_SSH_KEY`
- Optional: `STAGING_APP_DIR` (defaults to `/opt/omni-reason`)
- Optional runtime secrets mapped in workflow:
  - `OMNI_GENERATOR_ENDPOINT`, `OMNI_GENERATOR_API_KEY`, `OMNI_GENERATOR_MODEL`
  - `OMNI_RERANKER_ENDPOINT`, `OMNI_RERANKER_API_KEY`, `OMNI_RERANKER_MODEL`
  - `OMNI_API_AUTH_KEY`, `OMNI_SECRETS_FILE`

Alternative secret loading mode:

- Set `OMNI_SECRETS_FILE` to a JSON file path with keys such as `OMNI_API_AUTH_KEY`, `OMNI_GENERATOR_API_KEY`, and `OMNI_RERANKER_API_KEY`.

## Deploy

```powershell
docker compose -f deploy/staging/docker-compose.staging.yml pull
docker compose -f deploy/staging/docker-compose.staging.yml up -d
```

## Verify

```powershell
Invoke-RestMethod -Method Get -Uri http://127.0.0.1:8000/health
Invoke-RestMethod -Method Get -Uri http://127.0.0.1:8000/metrics
```

Generate hosted-staging preflight evidence:

```powershell
.\.venv310\Scripts\python.exe scripts/staging_preflight.py --out-json reports/staging_preflight_report.json --out-md reports/staging_preflight_report.md
```

Run deployed API smoke tests:

```powershell
.\.venv310\Scripts\python.exe scripts/staging_smoke.py --base-url http://127.0.0.1:8000 --api-key <your-api-key> --out-json reports/staging_smoke_report.json --out-md reports/staging_smoke_report.md
```

## Rollback

```powershell
./deploy/staging/rollback.ps1 -ImageTag "<previous-tag>"
```

## Notes

- Replace image `ghcr.io/owner/repo/omni-rag-backend:latest` with your real repository path.
- CI workflow in `.github/workflows/ci-cd.yml` runs tests, executes release benchmark, validates Gate D via `scripts/check_gate_d.py`, publishes images, and can deploy over SSH when staging secrets are configured.
