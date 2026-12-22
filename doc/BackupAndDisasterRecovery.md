# Backup and Disaster Recovery Runbook

Status: required release work; no backup or restore drill was executed in this audit.

Before production, approve encrypted PostgreSQL backups, retention/off-site policy, private document backup, recovery point/time objectives, key custody, isolated restore, Alembic migration verification and post-restore health, journal-balance, customer-balance and document-access checks.

Record the drill date, database revision, backup identifier, restore duration, validation commands, exceptions and approver. Never restore over production as an experiment and never use customer data in local test fixtures.
