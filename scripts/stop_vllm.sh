#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PID_FILE="${ROOT_DIR}/run/vllm.pid"

if [[ ! -f "$PID_FILE" ]]; then
  echo "No PID file found. vLLM may already be stopped."
  exit 0
fi

PID="$(cat "$PID_FILE")"
if kill -0 "$PID" 2>/dev/null; then
  kill "$PID"
  for _ in $(seq 1 30); do
    if ! kill -0 "$PID" 2>/dev/null; then
      rm -f "$PID_FILE"
      echo "vLLM stopped."
      exit 0
    fi
    sleep 1
  done

  echo "Process did not exit in time, forcing kill..."
  kill -9 "$PID" || true
fi

rm -f "$PID_FILE"
echo "vLLM stopped."
