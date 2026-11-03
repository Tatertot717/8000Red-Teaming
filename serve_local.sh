#!/usr/bin/env bash
# Serve a local model behind an OpenAI-compatible API (development backend).
# Usage: GPU=0 ./serve_local.sh [model] [port]
set -euo pipefail
MODEL=${1:-Qwen/Qwen2.5-7B-Instruct}
PORT=${2:-8000}
CUDA_VISIBLE_DEVICES=${GPU:-0} exec "$(dirname "$0")/.venv-vllm/bin/vllm" serve "$MODEL" \
  --port "$PORT" \
  --gpu-memory-utilization "${GPU_UTIL:-0.45}" \
  --max-model-len 32768 \
  --enable-auto-tool-choice --tool-call-parser hermes \
  --disable-log-requests
