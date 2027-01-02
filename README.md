# Atbridge Loan Management System

Atbridge Loan is a React/Vite frontend with a FastAPI/SQLAlchemy backend. The supplied UI/UX archive is preserved at `ui_ux/untitled.zip`; its extracted React foundation lives in `frontend/`.

## Current implementation

- React + TypeScript + Vite public/customer/admin UI foundation.
- FastAPI API under `/api/v1` with health/readiness endpoints.
- Argon2 password hashing, password-based customer/staff login, revocable HttpOnly sessions and CSRF-protected mutations.
- Seven-step customer registration and API-persisted personal/employment/financial/identity/document/next-of-kin/guarantor onboarding, server-side save/resume drafts, conditional document requirements, encrypted sensitive fields with masked output, protected document upload/download, role checks, audit events, published loan products and loan applications.
- Server-side loan quotes, monthly repayment schedules, staff maker-checker approval, offer acceptance, disbursement, idempotent repayments, loan statements, zero-balance settlement and balanced journal postings.
- Staff account management, manual KYC decisions, account activation/deactivation, single-use expiring password-reset tokens, persisted organisation theme settings, loan summary reporting and interest-adjustment maker-checker workflow.
- SQLAlchemy models and Alembic migration configuration for PostgreSQL.
- SQLite is available only as a local smoke-test fallback when PostgreSQL credentials are unavailable. PostgreSQL remains the target database. The Alembic history must be applied before seeding.
- OTP is deliberately not implemented. External KYC, payment, payroll, bureau and messaging integrations remain `not_configured`.
- The local development frontend is pinned to `http://127.0.0.1:5173/`; the backend runs at `http://127.0.0.1:8000/`.

## Setup

1. Configure `backend/.env` and `frontend/.env`. This workspace includes local development values; on a fresh checkout, copy the corresponding `.env.example` files first. The backend `.env` currently uses the synthetic SQLite smoke database. Use PostgreSQL for application verification when credentials are available.
2. Run `./scripts/setup-dev.ps1` from PowerShell.
3. Set `ATBRIDGE_SUPERADMIN_EMAIL`, `ATBRIDGE_SUPERADMIN_NAME` and `ATBRIDGE_SUPERADMIN_PASSWORD` to the approved super-admin values, then run `./scripts/seed-dev.ps1`.
4. Start the full local stack with `./scripts/start-all.ps1`. It starts the API, frontend and the supervised communication worker. For separate terminals, use `./scripts/start-backend.ps1`, `./scripts/start-communication-worker.ps1` and `./scripts/start-frontend.ps1`.

## URLs

- Public website: http://127.0.0.1:5173/
- Customer registration: http://127.0.0.1:5173/register
- Customer onboarding alias: http://127.0.0.1:5173/customer/onboarding
- Customer login: http://127.0.0.1:5173/login
- Customer dashboard: reached after a successful customer login
- Dedicated admin login: http://127.0.0.1:5173/secure-atbridge-admin
- Admin dashboard: http://127.0.0.1:5173/admin
- Loan overview: http://127.0.0.1:5173/admin/loans
- Loan products: http://127.0.0.1:5173/admin/loan-products
- Create loan product: http://127.0.0.1:5173/admin/loan-products/create
- Loan applications: http://127.0.0.1:5173/admin/loan-applications
- Loan approval queue: http://127.0.0.1:5173/admin/loan-approvals
- API health: http://localhost:8000/api/v1/health
- API readiness: http://localhost:8000/api/v1/ready
- API docs: http://localhost:8000/docs
- Communication management: http://127.0.0.1:5173/admin/communication

The current SQLite smoke database is synthetic and is not a production data store. Uploaded development documents are kept under the ignored `private_uploads/` directory; production should use private object storage and malware scanning.

## Automated communication operations

Communication processing is database-backed and does not depend on an open
browser or an administrator clicking a button. The supervised worker evaluates
repayment, birthday and approved special-day rules, rechecks installment status
before dispatch, processes the transactional email outbox, retries eligible
failures and records a heartbeat in `communication_automation_state`.

For a deployment that runs one process per service, use
`python -m app.communication_worker --interval 30` as the managed worker
command. The provided `backend/start.sh` starts the worker beside FastAPI for
single-container deployments. Configure provider credentials, verified sender
domains and webhook secrets before enabling live outbound delivery. Local and
staging defaults keep email sandboxed.

## Dynamic offer letters

Authorized approval now generates an immutable, database-linked PDF offer snapshot in the private document directory using the supplied Service Connect Limited offer wording. Customers can view or download it from the offer-detail page, and the existing acceptance flow remains the gate before disbursement. Configure `OFFER_LETTER_*` values in the backend `.env`; the default `OFFER_LETTER_LIVE_ENABLED=false` keeps generated documents in preview mode until the contracting entity and supplied wording are legally confirmed. See `doc/OFFER_LETTER_TEMPLATE_MAPPING.md` and `doc/OFFER_LETTER_POLICY_CONFIRMATION.md`.

The customer offer-detail page also provides the authenticated PDF viewer and sign-and-accept flow at `/customer/offer-letters/{applicationId}`. Typed signatures are matched to the registered customer name; drawn signatures are stored privately. Accepted offers receive a separate accepted PDF and the original issued PDF remains available.

## Verification

```powershell
Push-Location backend; python -m pytest -q; Pop-Location
Push-Location frontend; npm.cmd run lint; npm.cmd run build; Pop-Location
```

The seeded development super-admin uses the email, name and password supplied through `ATBRIDGE_SUPERADMIN_EMAIL`, `ATBRIDGE_SUPERADMIN_NAME` and `ATBRIDGE_SUPERADMIN_PASSWORD`. These values belong only in the local ignored `.env` file and must never be committed or documented.

## Loan management structure

Loan management now uses dedicated browser routes for the overview, product list, product creation/editing/details, applications and approval queue. Product drafts, version snapshots and lifecycle transitions remain persisted through the existing FastAPI and SQLAlchemy services. Later operational modules are visible in the sidebar with honest unavailable states until their approved workflows are implemented.
### Simplified lending workflow (2026-12-11)

The mandatory nine-step product wizard has been replaced by a single-page form at `/admin/loan-products/create`. It captures product information, amount limits, interest period, duration in days, repayment frequency, calculation method, optional processing fee, availability and collapsed advanced settings. Save Draft persists an unpublished product; Save & Publish performs the authorised publish/activate flow.

Customer loan applications are available from `/dashboard/loans`. Administrators review applications at `/admin/loan-applications/:applicationId`, where a per-application interest rate can be proposed and independently approved. The approved rate is used to calculate the offer; it does not change the product default. Customers can review and accept issued offers from `/dashboard/loans`, after which authorised staff can record disbursement at `/admin/loan-disbursements`.

## Unified collection operations

Collection agents operate inside the existing staff administration portal. Existing staff accounts can be linked to a collection profile and assigned the configurable Collection Agent role; linking never creates a duplicate login or password store. Collection permissions and assignment scope are enforced by the backend, while the responsive collection workspace is available at `/admin/collections`. Staff role management is available at `/admin/staff`. See `doc/CollectionAgentManagement.md` for the workflow, permission model, testing URLs and outstanding production dependencies.

## Production-readiness audit

The current release is **not ready for production**. See `doc/SystemAudit.md`, `doc/SecurityAudit.md` and `doc/ProductionReadiness.md`. Local SQLite smoke tests and frontend checks pass, but PostgreSQL validation, backup/restore, approved accounting configuration, provider sandboxes and browser UAT remain outstanding. Finance staff can review the live readiness and read-only GL integrity checks at `/admin/accounting/settings`.

Staging preparation includes `scripts/validate-postgresql.ps1`, `scripts/backup-postgresql.ps1`, `scripts/verify-backup.ps1` and `scripts/restore-postgresql.ps1`. The phase checklist is in `doc/StabilisationChecklist.md`. These scripts require an isolated database and secure credential mechanism; they do not reset active databases or accept passwords on the command line.
