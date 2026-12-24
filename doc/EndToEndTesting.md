# End-to-End Testing and Verification

## Automated evidence

- Backend: `python -m pytest -q` — 20 passed and 1 PostgreSQL-only concurrency test skipped on the local SQLite smoke database.
- Alembic: `python -m alembic upgrade head` — passed locally through `x0y1z2a3b4c5`.
- Frontend: `npm.cmd run lint` — passed.
- Frontend: `npm.cmd run build -- --configLoader runner` — passed with the existing large-chunk warning.

The backend tests cover authentication/reset, onboarding, lending lifecycle and idempotency, offer signatures, multiple templates, KYC, collection staff and accounting readiness/integrity endpoints. They do not prove PostgreSQL isolation, browser layout, external providers or production operations.

## Required manual lifecycle

Use isolated synthetic records to walk registration, KYC review, product/application/assessment/approval, offer acceptance, disbursement, partial and verified repayment, journal creation, bank import/reconciliation, overdue/recovery, settlement, documents, reversal/reopen and audit history. Verify database state and ledger balance after each financial transition.

## Required negative checks

Test cross-customer URL/API access, missing CSRF, revoked sessions, inactive staff, removed permissions, self-approval/self-remittance verification, duplicate idempotency keys, closed periods, deactivated accounts, mismatched reconciliation amounts, duplicate bank rows and concurrent retries.
