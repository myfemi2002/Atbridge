# Stabilisation and Staging Checklist

Assessment date: 2026-12-22

This checklist records repository evidence only. A checked item means the implementation or runbook exists; it does not mean that a production deployment has been approved.

## Completed in this phase

- [x] PostgreSQL target and SQLite smoke-mode boundaries are documented.
- [x] Fresh-schema and controlled-upgrade validation script is available.
- [x] PostgreSQL-only concurrent journal idempotency test is present and explicitly skips on SQLite.
- [x] Password-reset request throttling is covered by an automated non-enumeration test.
- [x] Backup, SHA-256 manifest verification and isolated restore scripts are available.
- [x] Staging backend/frontend environment templates are available without real credentials.
- [x] Institutional configuration, external integration and production release checklists are documented.
- [x] Local regression suite passes: 20 passed, 1 PostgreSQL-only test skipped.
- [x] Frontend lint and production build pass.

## Required before staging/UAT

- [ ] Atbridge-approved PostgreSQL role, isolated database and secure secret delivery.
- [ ] Fresh migration and controlled upgrade run against PostgreSQL, with the final Alembic revision recorded.
- [ ] PostgreSQL precision, isolation, locking, journal idempotency and concurrency results recorded.
- [ ] Finance-approved chart of accounts, event mappings, periods, classifications and settlement policies.
- [ ] Encrypted backup and restore drill completed with retention, ownership and recovery-time evidence.
- [ ] Staging deployment, health/readiness checks, private storage, HTTPS and monitoring verified.
- [ ] Provider sandbox configuration and webhook/replay tests completed where applicable.
- [ ] Browser UAT completed for customer, operations, KYC, approval, finance, collection, recovery and auditor roles.

## Required before production

- [ ] Security review and dependency/vulnerability assessment signed off.
- [ ] Production secrets, cookie policy, encryption-key custody, backups and alerting approved.
- [ ] Client UAT and named business/finance/security/operations approvals recorded.
- [ ] Rollback, incident response and disaster-recovery contacts confirmed.
- [ ] Release checklist completed with an authorised deployment decision.

## Commands

```powershell
./scripts/validate-postgresql.ps1 -Database atbridge_test -User atbridge_app
./scripts/backup-postgresql.ps1 -Database atbridge_staging -User atbridge_app
./scripts/verify-backup.ps1 -BackupDirectory .\backups\<backup-directory>
./scripts/restore-postgresql.ps1 -BackupDirectory .\backups\<backup-directory> -TargetDatabase atbridge_test -ConfirmRestore
```

All commands require an approved secure PostgreSQL credential mechanism. They do not accept passwords on the command line, do not target production-like database names and do not reset the active development database.
