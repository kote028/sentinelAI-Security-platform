#!/usr/bin/env bash
set -eu
COOKIE_SECURE=false .venv/bin/uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --no-access-log &
api=$!
trap 'kill "$api" 2>/dev/null || true' EXIT
cd frontend
npm run dev
