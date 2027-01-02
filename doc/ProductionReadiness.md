# Production Readiness Report

## 2027-01-02 communication automation update

The communication management flow now runs through a supervised database-backed
worker. `scripts/start-all.ps1` starts the worker for local development and
`backend/start.sh` starts it beside FastAPI for the existing single-container
deployment shape. A separate managed process may use
`python -m app.communication_worker --interval 30`.

- Communication and email tests: **13 passed**.
- Other backend regression chunks: **39 passed, 1 PostgreSQL-only test skipped**.
- Combined backend evidence: **52 passed, 1 skipped**, with the existing
  Starlette/httpx deprecation warning.
- Frontend TypeScript validation: passed.
- Frontend production build: passed using Vite's `runner` config loader because
  the default config bundler was blocked by a local `.vite-temp` file lock; the
  existing large JavaScript chunk warning remains.
- `alembic upgrade head`: passed at `d6e7f8a9b0c1`.
- `alembic check`: still reports the pre-existing broad metadata drift in the
  SQLite smoke database; the new automation tables themselves are migrated.

Live provider delivery was not claimed. The local worker verification used a
process-local `EMAIL_LOCAL_SANDBOX=true` override because the ignored local
`.env` contains a non-empty provider setting and has sandbox disabled. No
provider credential was printed, changed or used for a live send.

## 2027-01-02 communication automation update

Communication Management now has a supervised background worker, a
database-backed lease/heartbeat, restart recovery, durable rule evaluation and
transactional email-outbox processing. The admin page reports persisted worker
health and supports an emergency pause; it no longer depends on a manual
"Run worker once" action. Local outbound email remains sandboxed and no live
provider has been activated.

Evidence for this slice:

- Communication, email delivery and welcome-email tests: **14 passed**.
- Disabled Property and Thrift module guard tests: **2 passed**.
- Admin-assisted customer capture regression: **1 passed**.
- Frontend TypeScript validation: **passed**.
- Frontend production build: **passed** with the existing Vite large-chunk warning.
- Alembic upgrade/current: **passed**, current head `d6e7f8a9b0c1`.
- Git whitespace check: **passed**; only existing pytest-cache permission warnings were emitted.

The full backend run produced **48 passed, 1 skipped and 3 failures**. The
failures were in the existing broad lending/admin regression run (one
interest-adjustment lifecycle assertion and two state-sensitive module/setup
assertions); the communication-focused and disabled Property/Thrift checks
listed above pass independently. PostgreSQL concurrency, live provider sends,
webhook signatures and browser acceptance remain unverified in this local
environment.

## 2027-01-01 stabilization update

The final dark-mode acceptance pass is complete without another visual redesign. The Atbridge Midnight palette, approved light mode, official logo handling, theme persistence and financial workflows remain intact.

### Updated evidence

- Full local backend regression: **40 passed, 1 PostgreSQL-only test skipped, 1 deprecation warning in 151.61 seconds**.
- The previously reported onboarding timeout was the prior 120-second command limit, not an application hang. The onboarding test passed independently and in the full suite.
- Frontend TypeScript validation (`npm.cmd run lint`) passed.
- Frontend production build passed; the existing Vite large-chunk warning remains.
- Alembic `upgrade head` passed at revision `b4c5d6e7f8a9`.
- Alembic `check` reports model metadata drift against the current SQLite schema. This is documented for migration review; no unapproved migration was created or applied.
- Existing local browser evidence covers light/dark public, authentication, customer and admin surfaces at desktop, tablet and mobile sizes. Owner-led financial workflow UAT is still required.

### Stabilization decision

The local development baseline is stable for continued implementation, but the application remains **NOT READY for production**. No database reset, push or deployment was performed during this acceptance pass.

Assessment date: 2026-12-22
Recommendation: **NOT READY for production**

## What is evidenced

- 20 backend tests pass locally; one PostgreSQL-only concurrency test is skipped on SQLite.
- Frontend typecheck and production build pass.
- Alembic reaches the latest revision on the local SQLite smoke database.
- Core workflows and their API/model foundations are present, permission guarded and documented.
- Journal posting is Decimal-based, balanced and idempotency-protected; a database unique source index was added for non-null/non-legacy source IDs.
- Accounting readiness and read-only GL integrity endpoints are live and deliberately report unresolved configuration.
- Reconciliation suggestions now use references, customer/loan context, amount and dates with explanations; manual confirmation remains required.
- PostgreSQL 18.4 is installed locally and accepting connections, but authenticated Atbridge database access is still unavailable; repeatable validation scripts are prepared.
- Backup, hash verification and isolated restore scripts are prepared; no backup or restore drill has been claimed.
- Staging environment templates, institutional handover checklist and production release checklist are now included.
- The phase checklist is recorded in `doc/StabilisationChecklist.md`.

## Blocking evidence still missing

1. Finance approval of chart, event mappings, reporting classifications, periods, currency, branch mappings and settlement/recognition policy.
2. PostgreSQL fresh/upgrade, precision, isolation, locking and concurrency verification. Local PostgreSQL is available, but credentials are required.
3. Encrypted backup and successful restore drill using approved key management.
4. Production secrets, HTTPS, secure cookies, encryption-key management, monitoring and deployment sign-off.
5. Approved provider sandbox tests for KYC, payments/bank, payroll, bureau, messaging and malware scanning.
6. Browser UAT across customer, operations, KYC, approval, finance, collection, recovery and auditor roles.
7. Completion of partial/multi-allocation reconciliation and formal classified financial statements/exports.
8. Staging/UAT deployment and client acceptance.

## Release decision

Do not deploy, send notifications, call live providers or mutate real financial records under this audit result. The next acceptable classification is “conditionally ready for controlled staging” only after the PostgreSQL, backup, security and UAT evidence is recorded. Production requires named finance/security/operations approval and a completed go-live checklist.

## Environment classifications

| Environment | Classification | Evidence / reason |
|---|---|---|
| Local development | READY WITH CONDITIONS | SQLite smoke database, 20-test suite and frontend build pass; not production-equivalent |
| Internal testing | READY WITH CONDITIONS | Synthetic local workflows and scripts are available; PostgreSQL/provider/backup execution remains pending |
| Staging/UAT | NOT READY | Templates and runbooks exist, but isolated deployment and PostgreSQL validation have not been executed |
| Production | NOT READY | Finance approvals, PostgreSQL, backup/restore, security review, integrations and client UAT remain open |
