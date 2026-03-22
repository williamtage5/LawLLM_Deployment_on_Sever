#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BASE_URL="${BASE_URL:-http://127.0.0.1:8000}"
MODEL_NAME="${MODEL_NAME:-lawllm-7b}"

"${ROOT_DIR}/scripts/start_vllm.sh"

echo "Waiting for vLLM to be ready..."
READY=0
for _ in $(seq 1 180); do
  if curl -sS "${BASE_URL}/v1/models" > /tmp/vllm_models.json 2>/dev/null; then
    if MODEL_NAME="$MODEL_NAME" python - <<'PY'
import json
import os
ok = False
target = os.environ["MODEL_NAME"]
with open('/tmp/vllm_models.json', 'r', encoding='utf-8') as f:
    data = json.load(f)
for item in data.get('data', []):
    if item.get('id') == target:
        ok = True
print('ok' if ok else 'no')
raise SystemExit(0 if ok else 1)
PY
    then
      READY=1
      break
    fi
  fi
  sleep 2
done

if [[ "$READY" -ne 1 ]]; then
  echo "vLLM not ready in time. Last logs:"
  tail -n 80 "${ROOT_DIR}/logs/vllm.log" || true
  exit 1
fi

echo "vLLM is ready. Running single-turn QA test..."
python "${ROOT_DIR}/scripts/ask_once.py" "请用一句话解释民法中的诚实信用原则。" --base-url "$BASE_URL" --model "$MODEL_NAME"

echo "Smoke test passed."
