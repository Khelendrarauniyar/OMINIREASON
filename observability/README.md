# Observability Runbook

This directory contains a staging-like observability stack for OR-030.

## Components

- Prometheus scrape config: `prometheus/prometheus.yml`
- Alert rules: `alerts/omni_rules.yml`
- Grafana dashboard provisioning: `grafana/provisioning/`
- Gate D dashboard JSON: `dashboards/gate_d_dashboard.json`

## Prerequisites

- Docker Desktop running
- Omni API running on host at `http://127.0.0.1:8000`

Start API in another terminal:

```powershell
.\.venv310\Scripts\python.exe -m uvicorn backend.api.main:app --host 127.0.0.1 --port 8000
```

## Start stack

```powershell
cd observability
docker compose -f docker-compose.observability.yml up -d
```

## Verify

- Prometheus targets: `http://127.0.0.1:9090/targets`
- Grafana: `http://127.0.0.1:3000` (admin/admin)
- Dashboard: Omni-RAG -> Omni-RAG Gate D Dashboard

## Fire-drill checks

Generate traffic:

```powershell
$body = @{
  question = "What causes evaporation?"
  evidence = @(
    @{ id = "E1"; text = "Evaporation happens when molecules at a liquid surface gain energy and escape into vapor."; source = "ScienceQA"; score = 0.9 }
  )
} | ConvertTo-Json -Depth 4

1..50 | ForEach-Object {
  Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/query -ContentType "application/json" -Body $body | Out-Null
}
```

Query examples in Prometheus:

- `sum(rate(omni_query_requests_total{route="/query"}[5m]))`
- `sum(rate(omni_query_latency_ms_sum[5m])) / clamp_min(sum(rate(omni_query_latency_ms_count[5m])), 0.001)`
- `sum(rate(omni_query_cache_hits_total[10m])) / clamp_min(sum(rate(omni_query_requests_total{route="/query"}[10m])), 0.001)`

## Stop stack

```powershell
cd observability
docker compose -f docker-compose.observability.yml down
```
