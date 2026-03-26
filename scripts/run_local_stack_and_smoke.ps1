param(
    [string]$PythonPath = ".\.venv310\Scripts\python.exe",
    [string]$ApiHost = "127.0.0.1",
    [int]$ApiPort = 8000,
    [string]$ApiKey = "",
    [string]$OutJson = "reports/staging_smoke_report_local.json",
    [string]$OutMd = "reports/staging_smoke_report_local.md",
    [switch]$WarnOnly,
    [switch]$StopApiAfterSmoke
)

$ErrorActionPreference = "Stop"

function Get-DotEnvValue {
    param(
        [string]$Path,
        [string]$Key
    )

    if (-not (Test-Path $Path)) {
        return ""
    }

    $line = Select-String -Path $Path -Pattern ("^" + [regex]::Escape($Key) + "=") -SimpleMatch:$false | Select-Object -First 1
    if (-not $line) {
        return ""
    }

    $value = $line.Line.Substring($Key.Length + 1).Trim()
    if ($value.StartsWith('"') -and $value.EndsWith('"') -and $value.Length -ge 2) {
        $value = $value.Substring(1, $value.Length - 2)
    }
    return $value
}

function Ensure-QdrantContainer {
    $exists = docker ps -a --format "{{.Names}}" | Select-String -Pattern "^omni-qdrant$" -Quiet
    if ($exists) {
        $running = docker ps --format "{{.Names}}" | Select-String -Pattern "^omni-qdrant$" -Quiet
        if (-not $running) {
            Write-Host "Starting existing Qdrant container (omni-qdrant)..."
            docker start omni-qdrant | Out-Null
        }
        return
    }

    Write-Host "Creating Qdrant container (omni-qdrant)..."
    docker run -d --name omni-qdrant -p 6333:6333 qdrant/qdrant:v1.13.2 | Out-Null
}

function Wait-ForHealth {
    param(
        [string]$Url,
        [int]$Attempts = 40,
        [int]$SleepSeconds = 2
    )

    for ($i = 1; $i -le $Attempts; $i++) {
        try {
            $resp = Invoke-WebRequest -Uri $Url -Method Get -TimeoutSec 5
            if ($resp.StatusCode -eq 200) {
                return $true
            }
        }
        catch {
            Start-Sleep -Seconds $SleepSeconds
        }
    }

    return $false
}

$repoRoot = Split-Path -Parent $PSScriptRoot
Set-Location $repoRoot

if (-not (Test-Path $PythonPath)) {
    throw "Python not found at $PythonPath"
}

if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
    throw "Docker is not installed or not in PATH."
}

if ([string]::IsNullOrWhiteSpace($ApiKey)) {
    $ApiKey = Get-DotEnvValue -Path ".env" -Key "OMNI_API_AUTH_KEY"
}
if ([string]::IsNullOrWhiteSpace($ApiKey)) {
    $ApiKey = "test-key"
}

$baseUrl = "http://$ApiHost`:$ApiPort"
$healthUrl = "$baseUrl/health"

Write-Host "== OmniReason One-Click Local Runner =="
Write-Host "Repo: $repoRoot"
Write-Host "Python: $PythonPath"
Write-Host "Base URL: $baseUrl"
Write-Host "Out JSON: $OutJson"
Write-Host "Out MD: $OutMd"

Write-Host "\n[1/5] Starting observability stack (Prometheus + Grafana)..."
docker compose -f observability/docker-compose.observability.yml up -d

Write-Host "\n[2/5] Ensuring Qdrant is running..."
Ensure-QdrantContainer

$startedApi = $false
$apiPid = $null

$alreadyHealthy = Wait-ForHealth -Url $healthUrl -Attempts 2 -SleepSeconds 1
if ($alreadyHealthy) {
    Write-Host "\n[3/5] API already running at $baseUrl"
}
else {
    Write-Host "\n[3/5] Starting API server (uvicorn)..."
    New-Item -ItemType Directory -Force -Path "reports" | Out-Null
    $stdoutPath = Join-Path $repoRoot "reports/local_api_stdout.log"
    $stderrPath = Join-Path $repoRoot "reports/local_api_stderr.log"

    $proc = Start-Process -FilePath $PythonPath `
        -ArgumentList "-m uvicorn backend.api.main:app --host $ApiHost --port $ApiPort" `
        -WorkingDirectory $repoRoot `
        -RedirectStandardOutput $stdoutPath `
        -RedirectStandardError $stderrPath `
        -PassThru

    $apiPid = $proc.Id
    $startedApi = $true
    Write-Host "API PID: $apiPid"

    $healthy = Wait-ForHealth -Url $healthUrl -Attempts 45 -SleepSeconds 2
    if (-not $healthy) {
        if ($startedApi -and $apiPid) {
            Stop-Process -Id $apiPid -Force -ErrorAction SilentlyContinue
        }
        throw "API did not become healthy at $healthUrl. Check reports/local_api_stdout.log and reports/local_api_stderr.log"
    }
}

Write-Host "\n[4/5] Running staging smoke tests..."
$smokeArgs = @(
    "scripts/staging_smoke.py",
    "--base-url", $baseUrl,
    "--api-key", $ApiKey,
    "--out-json", $OutJson,
    "--out-md", $OutMd
)
if ($WarnOnly) {
    $smokeArgs += "--warn-only"
}

& $PythonPath @smokeArgs
if ($LASTEXITCODE -ne 0) {
    if ($startedApi -and $apiPid -and $StopApiAfterSmoke) {
        Stop-Process -Id $apiPid -Force -ErrorAction SilentlyContinue
    }
    throw "Smoke test failed. See $OutJson and $OutMd"
}

Write-Host "\n[5/5] Completed successfully."
Write-Host "Smoke report JSON: $OutJson"
Write-Host "Smoke report MD: $OutMd"
Write-Host "Grafana: http://127.0.0.1:3000"
Write-Host "Prometheus: http://127.0.0.1:9090"

if ($startedApi -and $apiPid -and $StopApiAfterSmoke) {
    Write-Host "Stopping API process (PID: $apiPid) because -StopApiAfterSmoke was set..."
    Stop-Process -Id $apiPid -Force -ErrorAction SilentlyContinue
}
elseif ($startedApi -and $apiPid) {
    Write-Host "API is still running (PID: $apiPid)."
    Write-Host "To stop manually: Stop-Process -Id $apiPid -Force"
}
