# Backup and Disaster Recovery Runbook

Status: backup/restore tooling is now prepared, but no backup or restore drill was executed in this audit.

Before production, approve encrypted PostgreSQL backups, retention/off-site policy, private document backup, recovery point/time objectives, key custody, isolated restore, Alembic migration verification and post-restore health, journal-balance, customer-balance and document-access checks.

Record the drill date, database revision, backup identifier, restore duration, validation commands, exceptions and approver. Never restore over production as an experiment and never use customer data in local test fixtures.

## Safe commands

Create a custom-format PostgreSQL backup and a SHA-256 manifest:

`./scripts/backup-postgresql.ps1 -Database atbridge_staging -User atbridge_app`

Verify hashes and the `pg_restore` catalogue:

`./scripts/verify-backup.ps1 -BackupDirectory <backup-directory>`

Restore only into a pre-created isolated test/UAT/staging database after verification:

`./scripts/restore-postgresql.ps1 -BackupDirectory <backup-directory> -TargetDatabase atbridge_uat_restore -ConfirmRestore`

The scripts refuse production-like database names, do not accept passwords on the command line and do not use `--clean` or overwrite an existing document restore path. Configure credentials through an approved `.pgpass`/`PGPASSFILE` or managed runtime secret.
