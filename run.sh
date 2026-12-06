#!/usr/bin/env bash
set -Eeuo pipefail

ROOT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
BACKEND_DIR="$ROOT_DIR/backend"
FRONTEND_DIR="$ROOT_DIR/frontend"

if [[ -f "$BACKEND_DIR/.venv/bin/activate" ]]; then
  source "$BACKEND_DIR/.venv/bin/activate"
elif [[ "$(uname -s)" =~ ^(CYGWIN|MINGW|MSYS) ]] &&
  [[ -f "$BACKEND_DIR/.venv/Scripts/activate" ]]; then
  source "$BACKEND_DIR/.venv/Scripts/activate"
else
  echo "No Bash-compatible virtual environment found at backend/.venv." >&2
  echo "Create one for this shell with: python -m venv backend/.venv" >&2
  exit 1
fi

if ! command -v python >/dev/null 2>&1; then
  echo "Python was not found after activating backend/.venv." >&2
  exit 1
fi

if ! command -v npm >/dev/null 2>&1; then
  echo "npm was not found. Install Node.js and npm, then try again." >&2
  exit 1
fi

if [[ ! -d "$FRONTEND_DIR/node_modules" ]]; then
  echo "Frontend dependencies are missing. Run 'npm install' in frontend first." >&2
  exit 1
fi

(
  cd "$BACKEND_DIR"
  python -m alembic upgrade head
  exec python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
) &
BACKEND_PID=$!

(
  cd "$FRONTEND_DIR"
  exec npm run dev -- --host 127.0.0.1
) &
FRONTEND_PID=$!

cleanup() {
  trap - EXIT INT TERM
  kill "$BACKEND_PID" "$FRONTEND_PID" 2>/dev/null || true
  wait "$BACKEND_PID" "$FRONTEND_PID" 2>/dev/null || true
}

trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

echo "Backend:  http://127.0.0.1:8000"
echo "Frontend: http://127.0.0.1:5173"
echo "Press Ctrl+C to stop both servers."

set +e
wait -n "$BACKEND_PID" "$FRONTEND_PID"
status=$?
set -e
exit "$status"
