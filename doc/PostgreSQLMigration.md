# PostgreSQL Migration and Data Validation

This document defines the safe migration path. It does not authorize replacing the active SQLite development database or changing any production database.

## Current assessment

- PostgreSQL service: installed locally as PostgreSQL 18.4 and accepting connections on `localhost:5432`.
- Application configuration: still uses the SQLite smoke database.
- PostgreSQL authentication: not verified; a passwordless `postgres` connection was rejected. Credentials must be supplied through an approved secret store, `.pgpass` or `PGPASSFILE`, never in source or command history.
- Alembic head: `x0y1z2a3b4c5` locally.
- PostgreSQL migration result: pending authenticated isolated-database execution.

The current local SQLite smoke database was inventoried read-only before this phase: 86 tables; users 1,931; customer profiles 768; loan products 97; loan applications 289; loans 121; repayments 148; journal entries 413; journal lines 1,003; bank statement transactions 0; loan settlements 0; audit events 8,977. These counts are baseline evidence only, do not include row contents and do not represent a data transfer or PostgreSQL validation.

## Fresh-schema validation

1. Create an empty isolated database named `atbridge_test` or `atbridge_uat` with an approved PostgreSQL role.
2. Configure a secure `.pgpass`/`PGPASSFILE` entry.
3. From the repository root run:

   `./scripts/validate-postgresql.ps1 -Database atbridge_test -User atbridge_app`

4. Record PostgreSQL version, starting revision, final revision, public table count, test result and any warnings.

The script refuses production-like database names and refuses an existing schema unless `-AllowExistingSchema` is explicitly supplied for a controlled upgrade test.

## SQLite-to-PostgreSQL data migration

No data migration was performed. Before any approved migration, create a SQLite backup, inventory table counts and financial totals, export/import through a reviewed process, correct sequences, compare customer/loan/repayment/ledger/reconciliation counts and totals, verify private-document hashes, and obtain a written cutover decision. Do not switch `DATABASE_URL` until that report is approved.
