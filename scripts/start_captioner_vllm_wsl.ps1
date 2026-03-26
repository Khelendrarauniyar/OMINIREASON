$ErrorActionPreference = 'Stop'

$repoRoot = Split-Path -Parent $PSScriptRoot
$wslScript = '/mnt/e/Projects/OmniReason/scripts/start_captioner_vllm_wsl.sh'

Write-Host 'Running Captioner vLLM startup inside WSL...'
wsl bash -lc "chmod +x $wslScript && $wslScript"
