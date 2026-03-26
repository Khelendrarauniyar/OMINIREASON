#!/usr/bin/env bash
set -euo pipefail

MODEL_PATH="/mnt/e/Projects/OmniReason/data/models/Qwen/Qwen3-Omni-30B-A3B-Captioner"
VENV_PATH="$HOME/venvs/omnireason_vllm"
PORT="8001"

if ! command -v python3 >/dev/null 2>&1; then
  echo "python3 is required in WSL." >&2
  exit 1
fi

if ! python3 -m venv --help >/dev/null 2>&1; then
  echo "python3-venv is missing. Install with:" >&2
  echo "  sudo apt update && sudo apt install -y python3-venv python3-pip" >&2
  exit 1
fi

if ! python3 -m ensurepip --version >/dev/null 2>&1; then
  echo "python3-venv/ensurepip is not ready. Install with:" >&2
  echo "  sudo apt update && sudo apt install -y python3-venv python3-pip" >&2
  exit 1
fi

if [ ! -d "$VENV_PATH" ]; then
  mkdir -p "$(dirname "$VENV_PATH")"
  python3 -m venv "$VENV_PATH"
fi

if [ ! -f "$VENV_PATH/bin/activate" ]; then
  echo "Virtual environment creation failed: $VENV_PATH/bin/activate not found" >&2
  echo "Run: sudo apt update && sudo apt install -y python3-venv python3-pip" >&2
  exit 1
fi

source "$VENV_PATH/bin/activate"

# Avoid failing on transient PyPI issues when packaging tools are already present.
PIP_COMMON_OPTS="--retries 10 --timeout 120"

if ! python -m pip --version >/dev/null 2>&1; then
  python -m ensurepip --upgrade
fi

if ! python -c "import vllm" >/dev/null 2>&1; then
  echo "vLLM not found in venv; installing..."
  python -m pip install $PIP_COMMON_OPTS -U pip setuptools wheel || \
    echo "Warning: pip/setuptools/wheel upgrade failed; continuing with existing versions."
  python -m pip install $PIP_COMMON_OPTS -U vllm
else
  echo "vLLM already installed in venv; skipping install step."
fi

if [ ! -d "$MODEL_PATH" ]; then
  echo "Model path not found: $MODEL_PATH" >&2
  exit 1
fi

echo "Starting vLLM on 0.0.0.0:$PORT using Captioner model"
python -m vllm.entrypoints.openai.api_server \
  --model "$MODEL_PATH" \
  --host 0.0.0.0 \
  --port "$PORT" \
  --tensor-parallel-size 1
