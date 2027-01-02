#!/usr/bin/env sh
set -eu

# Northflank's command field does not interpret shell operators reliably.
# Keep migration and server startup in one executable script instead.
python -m alembic upgrade head
python -m app.seed

# A single supervised communication service handles reminder evaluation,
# durable scheduled messages and the transactional email outbox. Its database
# lease prevents duplicate scheduling if the deployment is scaled temporarily.
python -m app.communication_worker --interval "${COMMUNICATION_WORKER_INTERVAL_SECONDS:-30}" &
worker_pid=$!
cleanup() {
  kill "$worker_pid" 2>/dev/null || true
  wait "$worker_pid" 2>/dev/null || true
}
trap cleanup EXIT INT TERM

uvicorn app.main:app --host 0.0.0.0 --port "${PORT:-8080}"
