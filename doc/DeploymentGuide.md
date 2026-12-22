# Deployment Guide

This is a preparation checklist; no production deployment was performed.

1. Build a reviewed frontend artifact with `npm.cmd run lint` and `npm.cmd run build`.
2. Run the FastAPI backend from a pinned dependency environment.
3. Configure PostgreSQL, `ALLOW_SQLITE_SMOKE=false`, managed secrets, encryption key, secure cookies, HTTPS-only origins and private document storage.
4. Apply Alembic migrations in a controlled release step; never reset a production database.
5. Seed only approved roles, permissions and reference data.
6. Verify `/api/v1/health`, `/api/v1/ready`, authentication, CSRF, permission denial, accounting readiness and the read-only GL integrity report.
7. Confirm providers are sandbox-tested/configured or visibly `not_configured`; do not simulate success.
8. Enable monitoring, redacted logs, alerting, backups and rollback/forward-fix procedures.
9. Obtain finance, security, operations and UAT sign-off before live financial mutations.

Local URLs: frontend `http://127.0.0.1:5173/`, API `http://127.0.0.1:8000/`, API docs `/docs`.
