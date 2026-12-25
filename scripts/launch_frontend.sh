#!/usr/bin/env bash
# Launch the Streamlit UI. Usage: bash scripts/launch_frontend.sh [port]
set -euo pipefail
cd "$(dirname "$0")/.."
PORT="${1:-8501}"
exec .venv/bin/streamlit run frontend/app.py \
  --server.port "$PORT" --server.headless true --browser.gatherUsageStats false
