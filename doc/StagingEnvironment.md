# Staging / UAT Environment

## Purpose

Staging is an isolated environment for internal testing and client UAT. It must not share a database, document storage, encryption key, session secret, provider credential, backup destination or log stream with development or production.

## Architecture

- React/Vite frontend served from an approved staging hostname.
- FastAPI backend with `APP_ENV=staging` and a staging-only CORS allow-list.
- PostgreSQL database named for staging/UAT, with a separate role and managed secret.
- Private persistent document storage for synthetic KYC, offers, receipts and settlement documents.
- Separate encrypted backup destination and monitoring/logging configuration.

The committed `backend/.env.staging.example` and `frontend/.env.staging.example` contain placeholders only. Replace them through deployment secrets; never commit real values.

## Staging gate

Run migrations against an empty staging database, execute the PostgreSQL validation script, seed approved synthetic roles/reference data, run the backend/frontend checks, verify health/readiness, perform the UAT matrix, and capture defects. External providers may remain disabled, but the UI must show `not_configured` and no fake success may be generated.

## Cutover safety

Staging must not point at a production hostname or database. Production deployment remains forbidden until the PostgreSQL, backup/restore, security, finance and client-UAT gates in `doc/ProductionReleaseChecklist.md` are signed off.
