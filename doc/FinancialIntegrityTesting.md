# Financial Integrity Testing

Local verification for the settlement/accounting slice on 2026-12-22:

- `python -m py_compile backend/app/main.py backend/app/models.py backend/app/schemas.py backend/app/finance.py` — passed.
- `python -m alembic upgrade head` against the existing SQLite smoke database — passed after making the additive migration SQLite batch-safe; no reset or seed replacement was used.
- `python -m pytest -q` — 20 passed and 1 PostgreSQL-only concurrency test skipped on the local SQLite smoke database.
- `npm.cmd run lint` — passed.
- `npm.cmd run build -- --configLoader runner` — passed; Vite reports the existing large-chunk warning.
- `git diff --check` — required before handoff.

The existing tests cover settlement zero-balance gates, repayment posting and authorization. Additional production acceptance still needs institution-approved mappings, PostgreSQL upgrade verification, concurrency tests, browser role/permission checks and finance sign-off for reports.
