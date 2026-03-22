#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
HOST="${HOST:-0.0.0.0}"
PORT="${PORT:-3000}"

echo "Starting static frontend on http://${HOST}:${PORT}"
cd "$ROOT_DIR"
python -m http.server "$PORT" --bind "$HOST"
