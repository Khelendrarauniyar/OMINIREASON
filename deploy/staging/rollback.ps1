param(
    [Parameter(Mandatory = $true)]
    [string]$ImageTag,
    [string]$ComposeFile = "deploy/staging/docker-compose.staging.yml"
)

$ErrorActionPreference = "Stop"

if (-not (Test-Path $ComposeFile)) {
    throw "Compose file not found: $ComposeFile"
}

Write-Host "Rolling back Omni API to image tag: $ImageTag"
$env:OMNI_IMAGE_TAG = $ImageTag

# Update API image tag through environment override and recreate only API service.
docker compose -f $ComposeFile pull api
if ($LASTEXITCODE -ne 0) {
    throw "Failed to pull API image for rollback"
}

docker compose -f $ComposeFile up -d --no-deps api
if ($LASTEXITCODE -ne 0) {
    throw "Failed to restart API service"
}

Write-Host "Rollback completed. Verify health endpoint at http://127.0.0.1:8000/health"
