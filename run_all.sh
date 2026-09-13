#!/usr/bin/env bash
set -euo pipefail

# run_all.sh
# Starts backend (using back/run.sh if present) in background and then
# runs the frontend runner in foreground so logs are visible.

ROOT_DIR="$(cd "$(dirname "$0")" && pwd)"
BACK_DIR="$ROOT_DIR/back"
FRONT_DIR="$ROOT_DIR/frontend"

echo "[run_all] root=$ROOT_DIR"

# Start backend
echo "[run_all] Starting backend..."
if [ -x "$BACK_DIR/run.sh" ]; then
  (cd "$BACK_DIR" && ./run.sh) &> "$ROOT_DIR/backend.log" &
  BACK_PID=$!
  echo "[run_all] backend pid=$BACK_PID (logs: $ROOT_DIR/backend.log)"
else
  echo "[run_all] run.sh not found or not executable in $BACK_DIR. Trying daphne command..."
  (cd "$BACK_DIR" && DJANGO_SETTINGS_MODULE=core.settings daphne -b 0.0.0.0 -p 8000 core.asgi:application) &> "$ROOT_DIR/backend.log" &
  BACK_PID=$!
  echo "[run_all] backend pid=$BACK_PID (logs: $ROOT_DIR/backend.log)"
fi

echo "[run_all] Waiting 2 seconds for backend to initialize..."
sleep 2

# Start frontend runner (foreground)
echo "[run_all] Starting frontend (foreground)..."
if [ -x "$FRONT_DIR/run_frontend.sh" ]; then
  cd "$FRONT_DIR"
  exec ./run_frontend.sh "$@"
else
  echo "[run_all] frontend/run_frontend.sh not found or not executable. Please run it manually:"
  echo "  cd $FRONT_DIR && ./run_frontend.sh"
  # Keep backend running in background; exit script
  exit 1
fi
