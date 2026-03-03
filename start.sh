#!/bin/bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"

export PYTORCH_ENABLE_MPS_FALLBACK=1
source "${ROOT_DIR}/venv/bin/activate"
cd "${SCRIPT_DIR}"

echo "Starting 4 workers..."
python worker.py 8001 &
python worker.py 8002 &
python worker.py 8003 &
python worker.py 8004 &

# Wait until all workers respond instead of a fixed sleep
echo "Waiting for workers..."
for PORT in 8001 8002 8003 8004; do
    until curl -sf http://localhost:$PORT/health > /dev/null; do
        echo "  waiting for worker:$PORT..."
        sleep 2
    done
    echo "  worker:$PORT ready ✓"
done

echo "All workers ready. Starting gateway on :8000"
uvicorn server:app --host 0.0.0.0 --port 8000 --log-level warning
