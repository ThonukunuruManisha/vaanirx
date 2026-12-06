#!/usr/bin/env bash
set -e

echo "=========================================================="
echo " Starting VaaniRx Prototype (Gemini Live + Google Cloud)"
echo "=========================================================="

if [ ! -d "backend/venv" ]; then
  echo "Creating Python virtual environment and installing backend dependencies..."
  python3 -m venv backend/venv
  ./backend/venv/bin/pip install --upgrade pip
  ./backend/venv/bin/pip install -r backend/requirements.txt
fi

if [ ! -d "frontend/node_modules" ]; then
  echo "Installing frontend dependencies..."
  npm --prefix frontend install
fi

echo "Clearing ports 8000 and 5173..."
lsof -ti :8000 | xargs kill -9 2>/dev/null || true
lsof -ti :5173 | xargs kill -9 2>/dev/null || true

cleanup() {
  echo "Stopping servers..."
  kill "$BACKEND_PID" "$FRONTEND_PID" 2>/dev/null || true
  exit 0
}
trap cleanup INT TERM

echo "Starting FastAPI backend on http://localhost:8000..."
./backend/venv/bin/uvicorn backend.main:app --host 0.0.0.0 --port 8000 &
BACKEND_PID=$!

for i in $(seq 1 40); do
  if curl -s http://localhost:8000/docs >/dev/null 2>&1; then
    break
  fi
  sleep 0.3
done

echo "Starting Vite React frontend on http://localhost:5173..."
npm --prefix frontend run dev -- --host 0.0.0.0 --port 5173 &
FRONTEND_PID=$!

wait
