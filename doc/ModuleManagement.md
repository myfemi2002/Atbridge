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

Only `super_admin` may manage the registry. Protected modules cannot be disabled. A module that is not operational cannot be enabled. Parent, dependency, portal, implementation and RBAC checks are evaluated before a module is reported as available. Core customer account, KYC, loan application, approval, product and servicing endpoints also call the shared availability guard.

## Frontend

Super Admins can open `/admin/settings/modules`. The page includes search, category filtering, portal toggles, operational status, implementation status, protected labels, version information and a confirmation dialog requiring a reason. The customer and admin shells load effective availability and reject direct navigation to a disabled module.

Interest Adjustment is registered for historical control but starts disabled and `partial`; enabling it is blocked until its implementation status is operational. This avoids presenting a placeholder workflow as live.

## Validation

The focused backend module tests cover idempotent seeding, Super Admin update/history, protected-module rejection, non-Super Admin denial and customer portal availability. Frontend typecheck/lint and production build are required for every module-management change. PostgreSQL migration execution remains a release check; the existing SQLite upgrade chain currently stops earlier at `c4e8b0a1d6f2` because that historical migration uses unsupported SQLite `ALTER TABLE ... ADD CONSTRAINT` syntax.
