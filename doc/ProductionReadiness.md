# Production Readiness Report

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
