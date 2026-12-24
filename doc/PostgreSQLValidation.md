# PostgreSQL Validation Plan

PostgreSQL is the production target. The local SQLite database is a smoke-test fallback and is not evidence of production readiness.

## Required run

1. Provision a disposable PostgreSQL database with no production data.
2. Set `DATABASE_URL=postgresql+psycopg://...` and `ALLOW_SQLITE_SMOKE=false`.
3. Run `python -m alembic upgrade head` from `backend`.
4. Run `python -m pytest -q` against that isolated database.
5. Verify fresh install, upgrade from the previous supported revision, foreign keys, the partial unique journal-source index, NUMERIC precision and period constraints.
6. Run concurrent duplicate disbursement, repayment, reversal, reconciliation and webhook/idempotency tests.

## Local assessment on 2026-12-22

- PostgreSQL 18.4 client tools are installed.
- The `postgresql-x64-18` Windows service is running and `pg_isready` reports `localhost:5432 - accepting connections`.
- Atbridge remains configured for `sqlite:///./atbridge_loan_smoke.sqlite3`.
- A passwordless connection test was rejected by PostgreSQL (`fe_sendauth: no password supplied`). No credential was guessed, stored or printed.
- The isolated validation script is prepared at `scripts/validate-postgresql.ps1` and will use a secure `.pgpass`/`PGPASSFILE` entry.

Status: PostgreSQL migration and financial tests remain **pending authenticated isolated-database execution**. No PostgreSQL result is claimed from SQLite evidence.
