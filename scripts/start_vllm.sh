#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
MODEL_PATH="${MODEL_PATH:-/root/autodl-tmp/LawLLM-7B}"
MODEL_NAME="${MODEL_NAME:-lawllm-7b}"
HOST="${HOST:-0.0.0.0}"
PORT="${PORT:-8000}"
DTYPE="${DTYPE:-float16}"
GPU_MEMORY_UTILIZATION="${GPU_MEMORY_UTILIZATION:-0.90}"
MAX_MODEL_LEN="${MAX_MODEL_LEN:-2048}"
QUANTIZATION="${QUANTIZATION:-}"
WAIT_FOR_READY="${WAIT_FOR_READY:-1}"
STARTUP_TIMEOUT="${STARTUP_TIMEOUT:-240}"

LOG_DIR="${ROOT_DIR}/logs"
RUN_DIR="${ROOT_DIR}/run"
PID_FILE="${RUN_DIR}/vllm.pid"
LOG_FILE="${LOG_DIR}/vllm.log"

mkdir -p "$LOG_DIR" "$RUN_DIR"

if [[ ! -d "$MODEL_PATH" ]]; then
  echo "Model path not found: $MODEL_PATH"
  exit 1
fi

if [[ -f "$PID_FILE" ]]; then
  OLD_PID="$(cat "$PID_FILE")"
  if kill -0 "$OLD_PID" 2>/dev/null; then
    echo "vLLM is already running (PID $OLD_PID)."
    if [[ "$WAIT_FOR_READY" == "1" ]]; then
      for _ in $(seq 1 "$STARTUP_TIMEOUT"); do
        if curl -sS "http://127.0.0.1:${PORT}/v1/models" > /tmp/vllm_models_start.json 2>/dev/null; then
          if MODEL_NAME="$MODEL_NAME" python - <<'PY'
import json
import os
target = os.environ["MODEL_NAME"]
with open("/tmp/vllm_models_start.json", "r", encoding="utf-8") as f:
    data = json.load(f)
ok = any(item.get("id") == target for item in data.get("data", []))
raise SystemExit(0 if ok else 1)
PY
          then
            echo "vLLM is ready."
            exit 0
          fi
        fi
        sleep 1
      done
      echo "vLLM process exists but not ready after ${STARTUP_TIMEOUT}s."
      tail -n 80 "$LOG_FILE" || true
      exit 1
    fi
    exit 0
  fi
  rm -f "$PID_FILE"
fi

CMD=(
  python -m vllm.entrypoints.openai.api_server
  --model "$MODEL_PATH"
  --served-model-name "$MODEL_NAME"
  --host "$HOST"
  --port "$PORT"
  --dtype "$DTYPE"
  --gpu-memory-utilization "$GPU_MEMORY_UTILIZATION"
  --max-model-len "$MAX_MODEL_LEN"
)

if [[ -n "$QUANTIZATION" ]]; then
  CMD+=(--quantization "$QUANTIZATION")
fi

nohup "${CMD[@]}" >"$LOG_FILE" 2>&1 &

PID=$!
echo "$PID" > "$PID_FILE"

echo "vLLM starting..."
echo "PID: $PID"
echo "Log: $LOG_FILE"
echo "Base URL: http://127.0.0.1:${PORT}/v1"
echo "Model name: $MODEL_NAME"

if [[ "$WAIT_FOR_READY" == "1" ]]; then
  echo "Waiting for vLLM readiness..."
  for _ in $(seq 1 "$STARTUP_TIMEOUT"); do
    if curl -sS "http://127.0.0.1:${PORT}/v1/models" > /tmp/vllm_models_start.json 2>/dev/null; then
      if MODEL_NAME="$MODEL_NAME" python - <<'PY'
import json
import os
target = os.environ["MODEL_NAME"]
with open("/tmp/vllm_models_start.json", "r", encoding="utf-8") as f:
    data = json.load(f)
ok = any(item.get("id") == target for item in data.get("data", []))
raise SystemExit(0 if ok else 1)
PY
      then
        echo "vLLM is ready."
        exit 0
      fi
    fi
    sleep 1
  done
  echo "vLLM did not become ready within ${STARTUP_TIMEOUT}s."
  tail -n 80 "$LOG_FILE" || true
  exit 1
fi
