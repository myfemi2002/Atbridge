# Changelog

## 2026-12-11 - Immediate loan product availability

### Changed
- Renamed the modal action from `Save Draft Product` to `Save`.
- New products saved through this modal are persisted with active/public status so they immediately appear in the customer loan-product catalogue and can be used for applications.

## 2026-12-11 - Loan product interest label correction

### Changed
- Renamed the create-product modal field from “Annual Interest Rate (%)” to “Interest Rate (%)” to match the approved product terminology; existing API storage and calculation behavior remain unchanged.

## 2026-12-11 - Modal loan product creation and canonical admin routing

### Changed
- Removed the permanent Create Loan Product panel from the queue layout and moved the existing database-backed form into an accessible, scroll-contained modal.
- Expanded the Loan Approval Queue to the full available content width and added a Manage Loan Products modal for existing lifecycle actions.
- Added validation/error preservation, loading protection, unsaved-change confirmation, Escape handling and background scroll locking.
- Updated admin section navigation to write canonical URLs such as `/admin/loans` instead of leaving customer-detail paths in the address bar.

### Verification
- Frontend TypeScript check passed.

## 2026-12-11 - Compact admin sidebar typography

### Changed
- Reduced admin rail navigation and badge typography to an 11px/10px compact scale while retaining readable 16px line height, icon size and click targets.

## 2026-12-11 - Admin sidebar typography refinement

### Changed
- Reduced admin sidebar navigation and logout lettering to the compact 12px label scale while preserving icon sizing and active navigation styling.

## 2026-12-11 - Admin loan queue desktop alignment refinement

### Changed
- Aligned the loan-management workspace to the reference composition at 100% zoom by using the full desktop content width, a 230px admin rail, full breadcrumb hierarchy and five-column KPI strip.
- Adjusted the loan page desktop grid, title scale, KPI height/icon scale and header search width to match the supplied design proportions.

### Verification
- `npm.cmd run lint` -> passed.
- `npm.cmd run build` -> passed; the existing large JavaScript chunk warning remains.

## 2026-12-11 - Admin loan approval queue redesign

### Changed
- Rebuilt `/admin/loans` to match the approved Loan Approval Queue reference layout: KPI cards, create-product form, queue filters, database-backed applications table, status badges and pagination.
- Added `fetchAdminApplications` and connected the queue to customer, product and application records from the backend.
- Added honest empty-state handling and corrected product status toast wording.

### Verification
- `npm.cmd run lint` -> passed.
- `npm.cmd run build` -> passed; the existing large JavaScript chunk warning remains.

## 2026-12-11 - Phase 3/4 workflow foundations

### Added
- Added additive database models and Alembic migration `b7c1f3a9d2e4` for product configurations and versions, application drafts/status history/corrections, notifications, departments, roles, permissions, role assignments and staff profiles.
- Added protected loan product create/detail/update/publish/activate/deactivate/archive/version APIs and a database-backed admin product manager.
- Added customer application draft save/resume/submit, customer history/withdraw/resubmit, admin correction request, notification read and protected staff/department/role/permission APIs.
- Replaced the customer loan application form's hardcoded products with the active backend product catalogue and persisted draft workflow.

### Verification
- `python -m pytest -q` -> 11 passed.
- `npm.cmd run lint` -> passed.
- `npm.cmd run build` -> passed; the existing large JavaScript chunk warning remains.

## 2026-12-11 - Customer management actions and details

### Added
- Added a database-backed Actions column to the admin customer directory with View Details, Edit Customer and Delete Customer actions.
- Added fixed-position, keyboard-dismissible action menus and a professional archive confirmation modal.
- Added `/admin/customers/:customerId` and `/admin/customers/:customerId/edit` flows with 13 organised customer detail tabs.
- Added backend detail, protected profile edit, suspend, activate, archive, restore and eligibility behavior using existing customer, onboarding, document, loan, repayment and audit records.
- Added audit events for customer detail access, edits, status changes and archive/restore actions.

### Safety
- Customer deletion is reversible archive behavior; financial, contractual and audit records are preserved.
- Sensitive bank and identity values remain masked; sensitive profile edits reset KYC to pending.

### Verification
- `python -m pytest -q` -> 9 passed.
- `npm.cmd run lint` -> passed.
- `npm.cmd run build` -> passed; the existing large JavaScript chunk warning remains.

## 2026-12-11 - Restore admin sidebar navigation

### Fixed
- Restored the desktop admin sidebar vertical flex layout so the navigation and footer render below the brand header instead of being clipped horizontally.

### Verification
- `npm.cmd run lint` -> pending.
- `npm.cmd run build` -> pending.

## 2026-12-11 - Dashboard scrollbar refinement

### Changed
- Styled customer and admin sidebar navigation with a slim 5px emerald scrollbar and hover feedback.
- Added a calmer 8px main dashboard scrollbar with a stable gutter, rounded track and thumb, and improved grab area.
- Kept scrolling contained inside the sidebar and dashboard content so the page itself does not jump.

### Fixed
- Moved the main dashboard scrollbar onto a full-width scroll container while keeping dashboard cards centered inside their existing max-width wrapper.
- The scrollbar now remains at the far right edge at reduced browser zoom levels, including 60%.

### Fixed
- Explicitly kept the sidebar, mobile drawer and main dashboard scroll containers left-to-right so their vertical scrollbars remain on the right edge.

### Verification
- `npm.cmd run lint` -> passed.
- `npm.cmd run build` -> passed; the existing large JavaScript chunk warning remains.

## 2026-12-11 - Independent dashboard scrolling

### Fixed
- Added a shared viewport-locked dashboard shell for admin and customer dashboards.
- Separated sidebar navigation scrolling from stationary branding/footer areas.
- Made main dashboard content independently scroll while keeping the top header visible.
- Added scroll-chain containment and body scroll locking for the admin mobile drawer.
- Preserved the existing navigation, branding, colours and dashboard functionality.

### Verification
- `npm.cmd run lint` -> passed.
- `npm.cmd run build` -> passed; the existing large JavaScript chunk warning remains.

## 2026-12-11 - Thin admin sidebar scrollbar

### Changed
- Added a persistent 4px scrollbar to the desktop admin sidebar so all navigation and footer actions remain reachable.
- Applied the same styled scrollbar to the mobile admin drawer with stable gutter spacing and hover feedback.

### Verification
- `npm.cmd run lint` -> passed.
- `npm.cmd run build` -> passed.

## 2026-12-11 - Admin dashboard transaction feed

### Changed
- Added database-backed recent confirmed disbursement and repayment transactions to the admin dashboard response.
- Replaced the admin dashboard’s demo transaction table with the API result and added an honest empty state.

### Verification
- `python -m pytest -q` -> 8 passed.
- Authenticated dashboard smoke check returned 200 with 10 recent database transactions.
- `npm.cmd run lint` -> passed.
- `npm.cmd run build` -> passed.

## 2026-12-11 - Admin customer directory legacy-profile fix

### Fixed
- Allowed the admin customer directory to serialize older profiles whose newly added onboarding fields are still `NULL`.
- Added a regression assertion for `GET /api/v1/admin/customers`.

### Verification
- `python -m pytest -q` -> 8 passed.
- `npm.cmd run lint` -> passed.
- `npm.cmd run build` -> passed.

## 2026-12-11 - Dashboard data integrity

### Changed
- Expanded the customer dashboard API with onboarding progress and owned loan applications.
- Expanded the admin dashboard API with database aggregates for customers, applications, loans, disbursements, repayments, outstanding balances, arrears and interest income.
- Removed fabricated admin KPI values, growth percentages, charts and portfolio mix figures; unavailable wallet/savings data is now labelled explicitly.
- Corrected remaining mojibake symbols in the admin dashboard.

### Verification
- `python -m pytest -q` -> 8 passed; one existing Starlette/httpx deprecation warning remains.
- `npm.cmd run lint` -> passed.
- `npm.cmd run build` -> passed; the existing large JavaScript chunk warning remains.

## 2026-12-11 — Separate admin login entry point

### Changed
- Added the dedicated admin login URL `http://127.0.0.1:5173/secure-atbridge-admin`.
- Removed staff-login switching from the normal customer `/login` page.
- Updated public admin links to open the dedicated staff login before entering the admin portal.
- Kept server-side staff authentication and role checks enforced through the staff login API.


## 2026-12-11 — Database-backed customer dashboard

### Changed
- Added a customer dashboard API that returns the authenticated customer profile, database-backed loans, disbursements and repayments.
- Removed seeded dashboard balances, savings, thrift, repayment and activity values from the customer view; unavailable wallet, savings and thrift records now display clear empty states.
- Corrected mojibake currency, bullet, dash and Naira symbols across the dashboard and customer subviews.

### Verification
- `python -m pytest -q` → 7 passed; one existing Starlette/httpx deprecation warning remains.
- `npm.cmd run lint` → passed.
- `npm.cmd run build` → passed; the existing large JavaScript chunk warning remains.

## 2026-12-11 — Browser URL routing

### Changed
- Added browser history routing so pages no longer remain at `/` while the in-app view changes.
- Registration is available at `/register` and `/customer/onboarding`; login, dashboard and admin pages now use `/login`, `/dashboard` and `/admin`.

### Verification
- `npm.cmd run lint` → passed.
- `npm.cmd run build` → passed; existing large JavaScript chunk warning remains.

## 2026-12-11 — Onboarding layout refinement

### Changed
- Removed the onboarding page width cap that caused the large unused space on the left side of the screen.
- Made the registration canvas fluid, widened the readable form area, increased field touch targets and added a mobile-friendly sticky action area.

### Verification
- `npm.cmd run lint` → passed.
- `npm.cmd run build` → passed; existing large JavaScript chunk warning remains.

## 2026-12-11 — Super-admin environment variable naming

### Changed
- Renamed the configurable super-admin variables to `ATBRIDGE_SUPERADMIN_EMAIL`, `ATBRIDGE_SUPERADMIN_NAME` and `ATBRIDGE_SUPERADMIN_PASSWORD` as requested.
- The seed command now reads these names from `backend/.env`; the legacy `ATBRIDGE_ADMIN_PASSWORD` remains a fallback.

## 2026-12-11 — Configurable super-admin seed identity

### Changed
- Super-admin seeding now reads configurable email, name and password values from the backend `.env` instead of using a hardcoded email/name.
- Kept the legacy `ATBRIDGE_ADMIN_PASSWORD` setting as a fallback for existing environments.

### Verification
- `.env` settings loaded successfully; configured account was seeded with the `super_admin` role.
- `python -m pytest -q` → 6 passed; `npm.cmd run lint` → passed.

## 2026-12-11 — Local environment configuration

### Added
- Created `backend/.env` and `frontend/.env` for local development, using SQLite smoke storage, backend port `8000`, frontend port `5173`, and matching CORS origins.
- Added `frontend/.env` to `.gitignore`; real environment files remain local and are not committed.
- Updated both environment examples to use the current `127.0.0.1:5173` frontend URL.

## 2026-12-10 — Phase 4 customer onboarding slice

### Added
- Seven-step customer registration and onboarding UI at `http://127.0.0.1:5173/`, with account, personal, employment, financial, identity/documents, family and review steps; no OTP is used.
- Server-side save/resume drafts, completion tracking, customer references, Nigerian state/LGA/bank/employment reference data, next-of-kin and guarantor records, declarations and submission status.
- Encrypted NIN/BVN/identity/bank values with lookup hashes and masked API output; duplicate identity detection and conditional staff ID/payslip requirements for government employment.
- Staff-assisted customer creation plus backend onboarding detail, correction-request and review endpoints.
- Alembic revisions `7c4d8a1f9b22` and `8d5e1f2a6b33`.

### Verification
- Fresh SQLite Alembic upgrade reached `8d5e1f2a6b33`.
- `python -m pytest -q` → 6 passed, 1 existing Starlette/httpx deprecation warning.
- `npm.cmd run lint` → passed; `npm.cmd run build` → passed with the existing large-chunk warning.

### Remaining
- PostgreSQL, browser UAT, production field-encryption key, malware scanning, notification delivery and complete admin review UI remain unverified or not configured.

## 2026-12-10 — onboarding evidence, statements and adjustment controls

### Added
- Persisted onboarding fields for gender, employment, salary commitments, bank suffix, next of kin and guarantor data, with redacted identity handling.
- Protected customer document upload/list/download endpoints with MIME allow-list, filename sanitisation, 10 MB limit and ownership/RBAC checks.
- Staff customer directory, manual KYC decisions, account activation/deactivation, loan statements, authoritative zero-balance settlement and loan summary reporting endpoints.
- Interest-adjustment migration `3b3795a91aac`, onboarding/document migration `066a0b17baca` and contact migration `3aea25ed4ba0`; the verified SQLite head is `3aea25ed4ba0`.
- Added a persisted public contact-submission queue and API-connected homepage contact form.
- Connected registration file selection and expanded onboarding fields to the API; connected admin dashboard customer/pending counts to the server dashboard endpoint.

### Verification
- `python -m pytest -q` → 5 passed, including the bounded failed-login throttle.
- `npm.cmd run lint` → passed; `npm.cmd run build` → passed.
- Refreshed live API health/readiness/docs, public product/quote and registration/onboarding smoke checks → passed.

Record factual project changes in reverse chronological order. This is a documentation baseline, not a software release or a record of passing tests. Do not invent commit IDs, dates, deployments or approvals.

## 2026-12-10 — Lending lifecycle and financial integrity slice

### Added
- Decimal quote and schedule engine supporting flat and reducing-balance methods with money rounding.
- Application review, maker-checker approval, offer acceptance and disbursement workflow.
- Loans, installments, repayments, idempotency keys and balanced double-entry journal records.
- Staff account creation/listing with validated roles and a secure single-use password reset flow.
- Backend theme persistence endpoint and customer dashboard server-loan synchronization.

### Verification
- Alembic clean upgrade from an empty SQLite smoke database reached head `53c98f375d31`.
- Backend `python -m pytest -q` — 4 passed, including lifecycle, maker-checker, duplicate repayment, customer ownership, password reset and balanced-ledger checks.
- Live API health/readiness, product quote, admin login and dashboard checks passed.

### Remaining
- PostgreSQL fresh/upgrade and concurrency tests, approved rate/affordability policy, full accounting/reconciliation, document/KYC workflows, provider integrations and browser UAT remain open.

## 2026-12-10 — Foundation slice and UI integration

### Added
- Integrated the supplied React/Vite UI prototype into `frontend/`, preserving the original archive at `ui_ux/untitled.zip`.
- Added FastAPI backend foundation under `backend/app/` with SQLAlchemy models for users, sessions, customer profiles, loan products, applications, audit events and theme settings.
- Added Argon2id password hashing, revocable HttpOnly session cookies, CSRF-protected mutations, customer/staff login, role checks and duplicate registration protection.
- Added public product, customer application and admin dashboard API endpoints.
- Added Alembic configuration and generated initial schema migration.
- Added PowerShell development/setup/seed/start/health scripts and root README instructions.

### Changed
- Connected customer login and registration screens to the backend API; removed demo auto-authentication and demo credentials from those flows.
- Changed the public loan-products page to load published products from the backend with loading, empty and error states.
- Set the default visible brand to Atbridge Loan and removed the prototype's OTP claim from public copy; authentication remains password-based.
- Updated the frontend dependency range to resolve the Vite 8/esbuild peer dependency conflict.

### Verification
- `backend`: `python -m pytest -q` — 2 passed.
- `backend`: Alembic initial migration and seed completed against the local SQLite smoke database.
- `frontend`: `npm.cmd run lint` — passed; `npm.cmd run build` — passed.
- Live: backend health/readiness, frontend root, customer registration/session/RBAC/CSRF flow, seeded staff login/dashboard and public products verified.

### Blockers
- PostgreSQL credentials and approved database access are not available; no existing database was changed.
- Source rights, financial policies, production reset-link delivery and external provider credentials remain unresolved.

## 2026-12-09 — Initial documentation baseline (proposed)

### Added
- PRD.md: complete 19-module lending requirements, individual loan interest adjustment, public website, onboarding, no-OTP authentication, dashboards and acceptance gates.
- design.md: UI/UX design system, Stitch screen brief, responsive layouts and role-based screen inventory.
- Architecture.md: proposed modular FastAPI/React/PostgreSQL architecture, domain entities, routes, financial and integration boundaries.
- rules.md and AGENTS.md: development guardrails, financial integrity, security, agent working protocol and handoff expectations.
- Task.md and Roadmap.md: phased dependencies, task IDs, release gates and manual acceptance approach.
- memory.md: known requirements, provisional decisions, open questions and implementation status.

### Decisions recorded
- No OTP during/after registration or login; password reset via secure expiring link proposed.
- Individual loan interest adjustments require independent approval and history preservation.
- Existing application has no external APIs according to developer; new provider capabilities are not configured by default.
- Dedicated application and source-code rights subject to written agreement. No other client's data to be imported.

### Verification and limitations
- Functional requirements were consolidated from the existing requirements document and conversation; implementation repository not inspected.
- No code implemented, migrations run, tests executed, providers verified or deployment performed in this documentation exercise.
- Client scope, provider selection, regulatory review, financial policies and delivery dates remain open.

## Entry template (copy when recording actual changes)
### YYYY-MM-DD — Task ID / release or milestone
- Added / Changed / Fixed / Security / Deprecated (only applicable categories).
- Files or commit reference (actual).
- Migration/configuration impact and rollback/forward-fix notes.
- Tests executed and actual results; checks not run and why.
- Acceptance status, blockers and next action.
## 2026-12-11 — Dedicated loan management and activation repair

### Added
- Dedicated admin loan overview, product list, product wizard, product details/edit pages, applications page, application details and approval queue routes.
- Expandable Loan Management sidebar navigation with active-state highlighting and honest placeholders for later operational modules.
- Database-backed product application lookup and admin application detail endpoints.

### Changed
- Product creation is now a full-page draft workflow instead of an active modal workflow.
- Product actions use status-aware menus and confirmation dialogs; repeated lifecycle clicks are disabled while a request is pending.
- Product lifecycle transitions are validated by the backend before changing the PostgreSQL/SQLAlchemy record or writing a version/audit event.

### Fixed
- Corrected the observed activation HTTP 404 by restarting the stale backend process serving an older OpenAPI schema. The current service registers `/api/v1/admin/loan-products/{product_id}/activate`.

### Verification
- `python -m pytest -q` -> 11 passed, one existing Starlette/httpx deprecation warning.
- `npm.cmd run lint` -> passed.
- `npm.cmd run build` -> passed; existing large JavaScript chunk warning remains.
- Live OpenAPI includes product lifecycle, product applications and admin application detail routes.
## 2026-12-11 — Simplified product creation and application terms

### Added
- Single-page admin product creation/edit form with day-based duration, explicit rate period, repayment frequency, optional fee and collapsed advanced settings.
- `term_days` compatibility fields for products, applications and active loans, with Alembic migration `c4e8b0a1d6f2` and migration-head merge `d7f1a2b3c4e5`.
- Per-application interest adjustment proposal and independent approval endpoints.
- Customer offer review/acceptance UI and an accepted-offer admin disbursement queue.

### Safety
- Product default rates are not changed by application-level adjustments.
- Loan approval is blocked while a proposed rate lacks independent approval.
- Disbursement continues to require an accepted offer and remains idempotent.

### Verification
- `python -m pytest -q` -> 11 passed.
- `npm.cmd run lint` -> passed.
- `npm.cmd run build` -> passed with the existing large-chunk warning.

## 2026-12-13 - Role-based loan review and approval queue

### Changed
- Removed individual authorized-person assignment from the loan application review experience and removed the assignment API actions. Legacy assignment columns remain untouched so historical records are preserved.
- Replaced the separate pre-disbursement interest-adjustment approval with an immediate, permission-checked `Save Adjusted Rate` action that records the actor, reason and application history.
- Forwarding now transitions applications to `pending_approval`; the admin approval queue and count are database-backed and scoped to `loan_approvals.view`.
- Approval/rejection and correction actions are protected by granular permissions, and the same authorized officer may review and approve an application.
- Added effective permission data to authenticated user responses and permission-aware loan navigation in the admin frontend.

### Verification
- `backend`: `python -m pytest -q` -> 11 passed, one existing Starlette/httpx deprecation warning.
- `frontend`: `npm.cmd run lint` -> passed.
- `frontend`: `npm.cmd run build -- --configLoader runner` -> passed; existing Vite config-loader and large-chunk warnings remain.

## 2026-12-13 - Permanent Loan Management visibility and Super Admin access

### Fixed
- Centralized active `super_admin` authorization in the backend so the role automatically satisfies administrative permission checks and does not depend on manually assigned permission rows.
- Added `is_super_admin` to authenticated user responses and a shared frontend authorization helper that recognizes the trusted backend role.
- Kept the Loan Management parent and applicable child pages independent of loan counts, approval counts, dashboard statistics, assignments and current application status.
- Added independent pending-approval count refresh events after forwarding, approving, rejecting or returning an application; the numeric badge hides at zero without removing the menu.

### Verification
- Added regression assertions for Super Admin login metadata and approval-queue access.
- PostgreSQL integration and manual browser acceptance remain outstanding; local SQLite smoke verification is used by the existing test suite.

## 2026-12-13 - Forwarded applications visible in approval queue

### Fixed
- Approval queue retrieval now includes pending, legacy awaiting-approval, in-review, approved and rejected application records so summary cards and filters use the same approval-stage scope.
- Sidebar approval counts remain limited to applications currently awaiting approval.
- Repeated forwarding returns the persisted pending state instead of creating duplicate history or notifications.
- Queue loading no longer discards applications when optional customer or product enrichment fails, and the empty state now describes the general approval queue.

### Verification
- `backend`: `python -m pytest -q` -> 11 passed, one existing Starlette/httpx deprecation warning.
- `frontend`: `npm.cmd run lint` -> passed.
- `frontend`: `npm.cmd run build -- --configLoader runner` -> passed; existing Vite config-loader deprecation and large-chunk warnings remain.

## 2026-12-13 - Dynamic offer-letter documents

- Added a structured four-page A4 PDF renderer for approved loan offers using persisted customer, product, application and offer data.
- Added immutable `loan_offer_documents` snapshots with template version, JSON source snapshot, private storage name and SHA-256 integrity digest.
- Added authenticated customer preview/download endpoints and customer offer-page PDF controls; approval generates the document before the customer can accept the offer.
- Added policy-safety documentation and preview watermarking so the supplied Service Connect sample terms are not silently adopted by Atbridge.
- Verification: `backend` `python -m pytest -q` -> 11 passed; `frontend` `npm.cmd run lint` -> passed; `frontend` `npm.cmd run build -- --configLoader runner` -> passed.

## 2026-12-13 - Customer offer preview and electronic acceptance

- Replaced the customer page's one-click acceptance with a visible sign-and-accept section using typed or drawn signatures and an explicit confirmation modal.
- Added authenticated embedded PDF preview, page navigation, zoom, fullscreen, download and print operations using the real stored four-page PDF.
- Added immutable acceptance records and separate accepted PDFs; the original issued PDF and SHA-256 reference remain unchanged.
- Added decline handling and admin acceptance/document endpoints. Preview-only documents remain blocked from production disbursement.
- Verification: `backend` `python -m pytest -q` -> 12 passed; `frontend` `npm.cmd run lint` -> passed; `frontend` `npm.cmd run build -- --configLoader runner` -> passed.

## 2026-12-13 - Complete applicant information in loan management

### Added
- Safe applicant summaries to admin loan application and approval responses, including customer identity, reference, contact, KYC/onboarding status, product name and forwarding actor.
- Applicant information card and tabs on application review: overview, personal, employment, financial/bank, KYC, documents, next of kin/guarantors and loan history.
- Applicant initials fallback for missing photos and a direct link to the existing customer profile route.
- Responsible actor names in application history where the actor account is still available.
- Approval queue fallback lookup for real customer names when older API responses omit the nested applicant summary.
- Loan application table fallback lookup for saved loan product names when older API responses omit the nested product name.
- Approval queue table simplified by moving KYC, forwarding actor and applied date into application details.

### Security
- No raw BVN, NIN, bank account or password values are returned. Applicant document links continue to require an authenticated authorized staff session.

### Verification
- `backend`: `python -m pytest -q` -> 11 passed, one existing Starlette/httpx deprecation warning.
- `frontend`: `npm.cmd run lint` -> passed.
- `frontend`: `npm.cmd run build -- --configLoader runner` -> passed; existing Vite config-loader deprecation and large-chunk warnings remain.

## 2026-12-13 - Customer Loan Centre and dedicated customer navigation

### Added
- Dedicated customer loan pages for the Loan Centre overview, available products, product details, applications, application details, offer letters, active loans, repayment schedule/history and loan history.
- Expandable Loans navigation in the customer sidebar with direct links to each loan workflow area.
- Canonical `/customer/...` URL mapping with compatibility for the previous `/dashboard/loans` path.
- Customer application submission and offer acceptance views backed by the existing FastAPI lending endpoints.

### Verification
- `backend`: `python -m pytest -q` -> 11 passed, one existing Starlette/httpx deprecation warning.
- `frontend`: `npm.cmd run lint` -> passed.
- `frontend`: `npm.cmd run build -- --configLoader runner` -> passed; existing Vite config-loader deprecation and large-chunk warnings remain.
