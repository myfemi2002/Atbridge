# Dynamic Module Management

## Purpose

Atbridge now has a database-backed module registry. It is the authoritative source for portal availability; hiding a menu item is only a usability feature and does not replace backend authorization.

## Registry

The additive migration `y1z2a3b4c5d6_module_management.py` creates:

- `modules`: stable key, labels, parent hierarchy, portal flags, operational and implementation status, protected flag, ordering, version and updater.
- `module_dependencies`: required module relationships.
- `module_history`: reasoned before/after configuration history.

Startup seeding is idempotent. Existing module operational settings are not overwritten, and no customer, loan or financial records are deleted or reset.

## API

- `GET /api/v1/admin/modules` — Super Admin registry view.
- `GET /api/v1/admin/modules/{id}` — module detail.
- `PATCH /api/v1/admin/modules/{id}` — reason-required, optimistic-version update.
- `POST /api/v1/admin/modules/bulk-update` — atomic status update for a selected set.
- `GET /api/v1/admin/modules/{id}/dependencies` — dependency view.
- `GET /api/v1/admin/modules/{id}/history` — configuration history.
- `GET /api/v1/modules/availability?portal=admin|customer` — effective availability for the signed-in user.

Only `super_admin` may manage the registry. Protected modules cannot be disabled. A module that is not operational cannot be enabled. Parent, dependency, portal, implementation and RBAC checks are evaluated before a module is reported as available. Relevant read, write, workflow, download, repayment, settlement, KYC, product, offer, credit-assessment, recovery and interest-adjustment endpoints call the shared availability guard; explicit endpoint permissions are still evaluated separately.

## Frontend

Super Admins can open `/admin/settings/modules`. The page includes search, category filtering, portal toggles, operational status, implementation status, protected labels, version information and a confirmation dialog requiring a reason. The customer and admin shells load effective availability, refresh it on route changes, focus/visibility changes and an eight-second interval, and reject direct navigation to a disabled module. Super Admin navigation retains visibility of disabled modules so configuration and history remain accessible.

Interest Adjustment is registered as an operational, disabled-by-default control. Its existing application-review and active-loan adjustment APIs are guarded by the registry, so a Super Admin can enable it from Module Management when institution approval is in place without changing the loan-product default rate.

## Financial servicing exception

`loan-management` can be paused for new lending without interrupting existing obligations. Loan products, applications, approvals and disbursements follow the parent state; active loans, repayments and settled-loan records remain available when their own module controls are enabled. Obsolete active-loan/disbursement dependency rows are removed during idempotent seeding so a prior configuration cannot silently reintroduce the unsafe dependency chain. Individual child settings are never overwritten when the parent is re-enabled.

## Migration compatibility

Revision `c4e8b0a1d6f2` now uses Alembic batch table recreation only on SQLite, with named foreign keys, and keeps direct `ALTER TABLE` operations on PostgreSQL. Batch recreation preserves rows and the final schema; it is a compatibility correction for a migration that could not previously complete on SQLite. The local existing database was not reset or upgraded as part of this audit. An isolated fresh SQLite upgrade reaches `y1z2a3b4c5d6` successfully. PostgreSQL execution still requires an isolated PostgreSQL URL and credentials.

## Validation

The backend suite now reports 25 passed and 1 PostgreSQL-only skipped test. Focused module tests cover idempotent seeding, Super Admin update/history, Interest Adjustment activation control, protected-module rejection, parent pause/re-enable behavior, servicing availability, non-Super Admin denial and customer portal availability. Frontend typecheck/lint and production build pass; Vite retains the existing large-chunk warning. PostgreSQL migration execution remains a release check because credentials for an isolated validation database were not available in this workspace.
