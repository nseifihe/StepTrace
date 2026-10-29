#!/usr/bin/env bash
# Start StepTrace. Usage: ./run.sh [openai|ollama|anthropic|mock]
# API keys go in app/.env (see .env.example); the backend reads it at startup.
# Backend on :8000 (serves the built front end). For live-reload front end, also run `npm run dev` in frontend/.
set -e
cd "$(dirname "$0")"
export STEPTRACE_PROVIDER="${1:-${STEPTRACE_PROVIDER:-openai}}"
if [ ! -d backend/.venv ]; then python3 -m venv backend/.venv && backend/.venv/bin/pip install -q -r backend/requirements.txt; fi
if [ ! -d frontend/node_modules ]; then (cd frontend && npm install); fi
if [ ! -d frontend/dist ]; then (cd frontend && npm run build); fi
echo "StepTrace: provider=$STEPTRACE_PROVIDER  http://localhost:8000"
cd backend && exec .venv/bin/uvicorn main:app --port 8000 --reload
