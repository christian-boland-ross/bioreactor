#!/usr/bin/env bash
set -Eeuo pipefail

ROOT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
BACKEND_DIR="$ROOT_DIR/backend"
FRONTEND_DIR="$ROOT_DIR/frontend"
VENV_DIR="$BACKEND_DIR/.venv"
VENV_PYTHON="$VENV_DIR/bin/python"

if ! command -v python3 >/dev/null 2>&1; then
  echo "Error: Python 3.10 or newer is required." >&2
  exit 1
fi

if ! python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)'; then
  echo "Error: Python 3.10 or newer is required." >&2
  exit 1
fi

if ! command -v node >/dev/null 2>&1 || ! command -v npm >/dev/null 2>&1; then
  echo "Error: Node.js and npm are required." >&2
  exit 1
fi

if ! node -e 'const [major, minor] = process.versions.node.split(".").map(Number); process.exit((major === 20 && minor >= 19) || (major >= 22 && (major > 22 || minor >= 12)) ? 0 : 1)'; then
  echo "Error: Node.js 20.19+ or 22.12+ is required." >&2
  exit 1
fi

if [[ ! -x "$VENV_PYTHON" ]]; then
  echo "Creating backend virtual environment..."
  python3 -m venv "$VENV_DIR"
fi

if ! "$VENV_PYTHON" -c 'import paho.mqtt.client, dotenv, websockets; from websockets.asyncio.server import serve' >/dev/null 2>&1; then
  echo "Installing backend dependencies..."
  "$VENV_PYTHON" -m pip install -r "$BACKEND_DIR/requirements.txt"
fi

if [[ ! -x "$FRONTEND_DIR/node_modules/.bin/vite" ]]; then
  echo "Installing frontend dependencies..."
  (cd "$FRONTEND_DIR" && npm ci)
fi

backend_pid=""
frontend_pid=""

stop_processes() {
  trap - EXIT INT TERM

  if [[ -n "$frontend_pid" ]] && kill -0 "$frontend_pid" 2>/dev/null; then
    kill "$frontend_pid" 2>/dev/null || true
  fi
  if [[ -n "$backend_pid" ]] && kill -0 "$backend_pid" 2>/dev/null; then
    kill "$backend_pid" 2>/dev/null || true
  fi

  if [[ -n "$frontend_pid" ]]; then
    wait "$frontend_pid" 2>/dev/null || true
  fi
  if [[ -n "$backend_pid" ]]; then
    wait "$backend_pid" 2>/dev/null || true
  fi
}

trap stop_processes EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

echo "Starting backend WebSocket server on ${BIOREACTOR_HOST:-127.0.0.1}:8000/ws"
(
  cd "$BACKEND_DIR"
  exec "$VENV_PYTHON" -m bioreactor.websocket.server
) &
backend_pid=$!

echo "Starting frontend at http://localhost:5173"
(
  cd "$FRONTEND_DIR"
  exec ./node_modules/.bin/vite --host 127.0.0.1
) &
frontend_pid=$!

echo "Press Ctrl+C to stop both services."
wait -n "$backend_pid" "$frontend_pid"
