#!/usr/bin/env sh
set -eu

# Northflank's command field does not interpret shell operators reliably.
# Keep migration and server startup in one executable script instead.
python -m alembic upgrade head
python -m app.seed
exec uvicorn app.main:app --host 0.0.0.0 --port "${PORT:-8080}"
