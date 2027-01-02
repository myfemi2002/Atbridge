# Changelog

## 2027-01-01 - Atbridge Midnight dark mode redesign

### Changed
- Replaced the legacy dark emerald surface system with the official Atbridge Midnight palette: `#0B1220` canvas, `#0F192B` header/sidebar, `#152238` cards, `#1C2B42` elevated surfaces, `#2548B8` action blue and `#A8CF38` dark-mode lime accent.
- Standardised light-mode primary actions and navigation on the supplied Atbridge navy/lime brand tokens without changing the approved light layout.
- Updated shared token application, active navigation fills, sidebar scrollbars, registration/onboarding dark styles and compatibility rules for older slate/emerald utility classes.
- Preserved semantic success, warning, danger and information colours and kept actual document previews eligible to remain white.
- Added dark-mode logo backing in public header/mobile placements because the supplied horizontal asset has navy lettering and no approved reversed logo variant.
- Expanded `doc/AtbridgeBrandGuidelines.md` with final light/dark HEX values, contrast evidence, semantic status conventions and component usage rules.

### Verification
- `frontend` `npm.cmd run lint` -> passed.
- `frontend` `npm.cmd run build` -> passed after a transient Vite `EPERM` temp-file failure on the first attempt; the existing large-chunk warning remains.
- Focused backend `py -m pytest tests/test_property.py tests/test_thrift.py tests/test_module_management.py -q` -> 11 passed, 1 warning.
- `py -m alembic upgrade head` -> passed on the local SQLite smoke database.
- Browser checks at 1440px, 768px and 390px covered public home, login, registration, customer dashboard and admin dashboard in dark mode; no horizontal overflow was observed. Light home, dark mobile navigation, logo visibility and theme switching were captured under `doc/acceptance-screenshots/`.
- Full backend `py -m pytest -q` reached 24 passed before the existing onboarding integration test exceeded the 120-second command limit; this redesign made no backend changes.

## 2027-01-01 - Corporate website content and official brand slice

### Added
- Added profile-backed corporate home, About, Services, How It Works, FAQ and Contact routes while preserving the existing history-based React router.
- Added the supplied Atbridge logo, symbol, favicon and Apple touch assets to `frontend/public/brand` and applied them to the public shell and key authentication/portal branding points.
- Updated public metadata and company copy to distinguish initial services from planned expansion and remove unsupported public claims.

### Verification
- `frontend` `npm.cmd run lint` -> passed.
- `frontend` `npm.cmd run build` -> passed with the existing Vite large-chunk warning.
- Local browser acceptance passed at desktop, tablet and mobile widths; CMS/content administration remains intentionally deferred and production-domain verification remains pending.

### 2027-01-01 - Corporate website completion pass

- Centralized official profile-backed copy in `frontend/src/data/corporateContent.ts` and documented that website CMS features are deferred.
- Reworked the public pages and shared shell to consume the static source, official brand assets and documented navy/lime tokens while preserving database-backed loan catalogue data and the real contact submission flow.
- Made Property and Thrift regression fixtures explicit about enabled module state and added endpoint coverage proving disabled modules remain blocked.
- Focused Property/Thrift tests: 7 passed; full backend suite: 40 passed, 1 PostgreSQL-only skipped; Alembic upgrade, frontend lint/build and public route matrix passed. Chrome screenshots were captured and inspected at desktop/tablet/mobile widths; live-provider and deployed-domain checks remain pending.

## 2026-12-24 - Individual and rotational thrift foundation

### Added
- Added separate `thrift-management` registry and permission scope, without folding thrift into Savings.
- Added versioned packages, individual accounts, rotational groups, server-side random allocation, schedules, contribution verification, payouts and default records through additive migration `z2a3b4c5d6e7`.
- Added admin and customer API routes plus first-pass admin/customer navigation and operational screens.
- Added focused thrift lifecycle and allocation tests and operator documentation.

### Verification
- Thrift API tests: 2 passed.
- Python compile, Alembic SQLite upgrade to head, frontend lint/typecheck and production build passed.
- PostgreSQL validation, full browser UAT and institution-approved thrift accounting mappings remain pending.

## 2026-12-24 - Module management completion and regression audit

### Fixed
- Fixed SQLite migration compatibility at `c4e8b0a1d6f2` with named foreign keys and dialect-specific Alembic batch operations.
- Removed stale lending dependency rows during idempotent registry seeding.
- Extended module-state enforcement to relevant KYC, lending, offer, credit, recovery, repayment, settlement and interest-adjustment API surfaces.

### Financial protection and synchronization
- Pausing Loan Management blocks new products, applications, approvals and disbursements while preserving enabled active-loan, repayment and settled-loan servicing.
- Interest Adjustment remains disabled by default but can be activated by Super Admin; its existing workflow remains separate from product default rates.
- Existing sessions refresh availability on focus/visibility changes and every eight seconds, without full-page reloads or filter resets.

### Verification
- Backend: 25 passed, 1 PostgreSQL-only test skipped.
- Frontend lint and production build passed. PostgreSQL migration execution and browser UAT remain pending.

## 2026-12-22 - Settlement completion and accounting foundation

### Added
- Added policy-versioned settlement quotation records, approval gates, refund controls and collateral-release workflow records.
- Added clearance-letter generation from an approved `clearance_letter` template, private storage, hash metadata and permission-checked admin/customer downloads.
- Added configurable chart-of-accounts fields, journal status/posting controls, accounting periods, mapping versions and bank statement import/reconciliation records.
- Added live admin Accounting & General Ledger and Reports & Audit surfaces for ledger balances, journal status, account setup and reconciliation review.

### Financial integrity
- Settlement closure still requires verified authoritative zero balances; no settlement discount, waiver, refund or account mapping is invented.
- Bank imports remain unposted until a reviewer matches them to an existing repayment; the import path cannot create a second repayment.
- Manual journals cannot directly alter loan subledger balances and cannot post into a closed or missing accounting period.

### Verification
- Existing SQLite database upgraded successfully with the additive accounting/reconciliation migration.
- Backend tests: 17 passed; frontend lint/typecheck and production build passed.
- Formal financial statements, production account codes, mappings, PostgreSQL verification and browser UAT remain approval-dependent.

## 2026-12-22 - Settled Loans and Closure Records

### Added
- Added settlement, early-settlement request and settlement-document persistence with an additive Alembic migration.
- Added admin summary, searchable directory, detail validation, request review, zero-balance reconciliation and PDF statement endpoints.
- Added customer settled-loan history and statement download integration.

### Financial integrity
- Settlement creation requires zero authoritative principal/interest/installment charges and no pending repayment verification.
- Confirmed repayment posting is the automatic settlement trigger; reversed repayments reopen the record and audit the correction.
- Early-settlement pricing is not fabricated: it remains a balance-based quote until an institution-approved policy is configured. Clearance letters remain disabled until an approved template is available.

### Verification
- `python -m alembic upgrade head` passed on local SQLite.
- `python -m py_compile backend/app/main.py backend/app/models.py backend/app/schemas.py` passed.
- `python -m pytest -q` passed: 17 tests.
- `npm.cmd run build -- --configLoader runner` passed.

## 2026-12-22 - Operational Loan Recovery

### Added
- Added database-backed recovery cases, follow-up activities and promises to pay.
- Added protected overdue queue and case detail APIs with branch scope and recovery permissions.
- Added automatic case synchronization from due unpaid instalments and confirmed repayment allocations.
- Replaced the admin Loan Recovery placeholder with live cards, ageing chart, filters, queue actions and case follow-up forms.

### Financial integrity
- The recovery module does not create repayment records or alter loan balances. Existing repayment posting remains the only allocation path.
- Pending/unverified repayments are excluded from overdue reduction.
- Grace periods, default thresholds, penalties, restructuring and waivers remain disabled until institution policy is approved.

### Verification
- `python -m alembic upgrade head` passed on the local SQLite smoke database.
- `python -m pytest -q` passed: 17 tests.
- `frontend` `npm.cmd run lint` passed. Vite build requires rerun outside the current temporary-file `EPERM` restriction.

## 2026-12-22 - KYC Queue Performance and Badge Stability

### Fixed
- Removed the KYC queue N+1 query pattern by building list rows from bulk database reads.
- Removed duplicate summary loading on the KYC page.
- Prevented the KYC navigation badge from disappearing during transient summary failures or aborted refreshes.

### Verification
- Local bulk payload benchmark: 856 customers in 0.925 seconds.
- `python -m pytest -q`: 17 passed.
- `frontend` `npm.cmd run lint` and `npm.cmd run build -- --configLoader runner` passed.

## 2026-12-22 - Loan Recovery Runtime Route Fix

### Fixed
- Added the missing recovery summary endpoint and ordered it before the dynamic numeric case route.
- Restarted the stale local backend process so `/admin/loan-recovery` uses the current API implementation instead of returning 404.

## 2026-12-21 - Unauthenticated onboarding entry fix

### Fixed
- The registration page no longer treats the expected unauthenticated onboarding-state response as an expired session.
- New visitors can remain on `/register` and create an account; authenticated customers still restore saved onboarding data when available.

### Verification
- `npm.cmd run lint` passed.
- `npm.cmd run build` passed; the existing Vite large-chunk warning remains.

## 2026-12-20 - Unified staff and collection operations

### Added
- Added `CollectionAgentProfile` and additive Alembic migration `q3r4s5t6u7v8_unified_collection_staff.py` so collection responsibility links to an existing staff account without duplicate credentials.
- Added granular `collections.*` permissions, configurable operational roles, a staff role-management screen and responsive collection workspace routes.
- Added backend collection dashboard, assigned-customer, history and receipt APIs with assignment scope, idempotent repayment reuse and remittance liability controls.

### Security and financial integrity
- Collection agents no longer receive the previous broad application/repayment grants by default.
- Agents cannot verify their own remittances or submit remittances above unremitted confirmed `agent_collection` funds.
- Direct bank/POS payments are not counted as agent-held cash.

### Verification
- `python -m alembic upgrade head` passed on the local SQLite smoke database.
- `python -m pytest -q` passed: 14 tests.
- `npm.cmd run build` passed; the existing Vite large-chunk warning remains.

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
## 2026-12-21 - Restore Super Admin Loan Management navigation

- Fixed the Admin Dashboard sidebar so the Loan Management section cannot be hidden by a delayed or incomplete permission hydration response for an active Super Admin.
- Super Admin now receives an explicit trusted-role override for all Loan Management links, including Loan Products, Loan Applications, Manage Template, Credit Assessment, Offer Letters, Disbursement, Active Loans, Interest Adjustment, Repayments, Loan Recovery and Settled Loans.
- Normal staff accounts remain filtered by their individual permissions, and backend authorization remains the security boundary.
- Normalized the frontend Super Admin role check to accept the canonical `super_admin` value consistently.
## 2026-12-21 - Correct pending Loan Applications sidebar badge

- Fixed the Loan Applications sidebar badge using the approval-queue count instead of the complete pending-application count.
- Added the protected `/api/v1/admin/loan-applications/count` endpoint, counting `submitted`, `resubmitted`, `pending_approval` and `awaiting_approval` records from PostgreSQL.
- The badge now uses the same pending status family shown by the Loan Applications page; the Loan Approvals count remains separate.
## 2026-12-21 - Prevent demo customer directory flash

- Removed the local demo-customer fallback from the Admin All Customers page.
- The directory now renders only database-backed customer records, with an explicit loading state while `/api/v1/admin/customers` is being fetched.
- Empty or failed database responses no longer display misleading demo customers.
## 2026-12-21 - Restore visible pending application badge

- Restored the numeric badge beside Loan Applications.
- Added a frontend fallback that calculates the badge from the loaded application statuses if the dedicated count endpoint is temporarily unavailable during backend restart/reload.
- The badge remains permission-aware and uses the same four pending statuses as the Loan Applications page.
## 2026-12-21 - Live customer directory updates

- The Admin All Customers directory now refreshes from PostgreSQL when opened, when the browser regains focus, and every 10 seconds while the page is open.
- Added a manual Refresh button and disabled browser caching for the customer directory request.
- Newly registered customers now appear automatically without requiring navigation away from the page.

## 2026-12-21 - Database-backed KYC Management

- Replaced the illustrative KYC queue with a protected, searchable and paginated database-backed queue with status summaries.
- Added dedicated customer KYC review routes, reviewer assignment, checklist decisions, information requests and audited approval/rejection actions.
- Added secure document review metadata and protected document review actions without exposing full NIN/BVN values.
- Added additive KYC review/check/requirement tables and configurable KYC requirement management.

## 2026-12-22 - Registration and onboarding UI redesign

- Redesigned `/register` around the approved reference layout with a responsive progress sidebar, segmented seven-step indicator, two-column form card, branded navigation and support footer.
- Preserved the existing registration, onboarding, conditional employment, document upload, review and submission API workflows.
- Removed Save and Continue Later from Step 1; later stages retain secure save-and-resume behavior, excluding passwords from saved drafts.
- Added password visibility controls, Nigerian phone formatting, explicit validation feedback, responsive mobile layout and dark-mode registration tokens.
- Refined registration actions with a compact desktop button, clearer wording and full-width mobile behavior.
- Added a lightweight KYC summary source so pending reviews appear in the admin badge and KYC cards even while the detailed queue is loading.
- Synchronized the sidebar badge with the KYC page summary, global branch scope and KYC status-change refresh events; confirmed zero counts now hide the badge.
- Reduced the KYC sidebar badge font and spacing for a compact fit.

## 2026-12-22 - Compact loan approval queue

- Reduced approval queue font size, letter spacing and row padding.
- Changed the approval table to a fixed, content-width layout and truncated long values to prevent the bottom horizontal scrollbar.

## 2026-12-22 - System audit and production-readiness controls

- Added the system, security, accounting configuration, financial statement, PostgreSQL, backup, deployment, UAT, end-to-end and production-readiness documents.
- Added accounting readiness, GL integrity and derived trial-balance APIs plus the `/admin/accounting/settings` route.
- Added a source uniqueness safeguard for non-legacy financial journals and rejected unsafe production configuration combinations.
- Improved reconciliation suggestions with scored reference/customer/loan/date/amount signals and prevented manual matches with mismatched amounts.
- Verification: backend `python -m pytest -q` -> 19 passed; local Alembic upgrade, frontend lint and production build passed. PostgreSQL, backup/restore and browser UAT remain unverified.

## 2026-12-22 - PostgreSQL and staging preparation

- Confirmed PostgreSQL 18.4 client/service availability without guessing or exposing credentials; authenticated Atbridge validation remains pending.
- Added isolated PostgreSQL migration/test validation, custom-format backup, SHA-256 verification and safe restore scripts.
- Added staging environment templates, migration guidance, institutional handover checklist, external integration matrix and production release gates.
- Added a PostgreSQL-only concurrent journal-source test and bounded password-reset requests.
## 2026-12-24 - Dynamic module management and feature control

- Added an additive, idempotently seeded module registry with parent hierarchy, portal flags, protected modules, implementation status, dependencies and configuration history.
- Added Super Admin-only module list/detail/update/bulk-update/dependency/history APIs with reason-required audited changes and optimistic version protection.
- Added effective portal availability responses and backend guards for core customer, KYC, loan product, application and approval operations.
- Added the responsive Super Admin Module Management screen at `/admin/settings/modules`; admin/customer shells now load availability and reject direct access to disabled modules.
- Registered Interest Adjustment as disabled/partial to preserve historical control without exposing a non-operational placeholder.
- Verification: `py -m pytest -q tests/test_module_management.py` -> 3 passed; frontend `npm.cmd run lint` -> passed; frontend `npm.cmd run build` -> passed with the existing large-chunk warning; Python compile -> passed. SQLite Alembic upgrade remains blocked by the earlier `c4e8b0a1d6f2` migration's SQLite constraint limitation; PostgreSQL and browser UAT remain outstanding.

## 2026-12-25 - Property purchase lifecycle completion

- Added property media records and authenticated media upload/serving endpoints.
- Added pending/verified/rejected/reversed payment controls with idempotency, duplicate reference protection, balance calculation, private PDF receipts and statements.
- Added instalment schedules, customer purchase detail history, document issuance, handover completion and gated sale finalisation.
- Added additive migration `b1c2d3e4f5a6_property_completion.py` using SQLite-safe Alembic batch operations.
- Verification: isolated property migration and end-to-end test passed; frontend TypeScript/lint passed; production build passed on retry after a transient Vite temp-file EPERM. Full legacy regression run had 24 passed, 4 unrelated environment/fixture failures and 1 PostgreSQL-only skip; browser UAT and PostgreSQL validation remain outstanding.

## 2026-12-25 - Property final completion media and financing integration

- Added additive migration `c1d2e3f4a5b6_property_gallery_financing.py` for managed media metadata, property financing options and verified funding allocations.
- Added signature-validated uploads, media list/update/delete controls, cover/order/caption/alternative-text metadata and authenticated MIME-aware serving.
- Added the customer property gallery with thumbnails, navigation, zoom, full-screen preview, optional exterior rotation and conditional panorama control.
- Connected property financing applications to existing loan products and credit assessment; verified loan disbursements allocate funding to the linked property purchase without duplicating loan repayment balances.
- Added persisted property reports and accounting-readiness warnings for missing Finance-approved mappings.
- Verification: isolated property migration and focused property tests passed; frontend lint passed and production build passed on retry with the existing large-chunk warning. PostgreSQL and browser acceptance remain pending.

## 2026-12-25 - Property final acceptance hardening

- Added migration `d1e2f3a4b5c6_property_reservation_integrity.py` with a partial unique index preventing conflicting active reservations for one property.
- Added row-locking around property approval, payment transitions, handover, finalisation and loan disbursement checks; duplicate payment conflicts now return controlled errors.
- Restricted unpublished property media to staff with the explicit media-management permission.
- Capped verified financing allocation at outstanding property funding and corrected customer statements to subtract verified financing separately from customer payments.
- Extended accounting readiness with persisted property-specific mapping and review issues without inventing Finance classifications.
- Added `doc/PropertyAccounting.md` and `doc/PropertyManagementUAT.md`.
- Verification: isolated full backend suite `30 passed, 1 skipped`; focused property suite `3 passed`; frontend lint/build passed; current head `d1e2f3a4b5c6`. PostgreSQL, real browser UAT and backup restoration remain unverified.
# 2027-01-01

- Added Communication Management APIs/UI, customer channel preferences, repayment reminder scheduling, template versioning, delivery history and focused tests.
- Added additive migration `c5d6e7f8a9b0_communication_management.py`.
- Fixed the local registration reference-data failure by loading the current backend process; `/api/v1/reference/states`, `/employment-categories` and `/banks` now return 200.
# 2027-01-02 - Admin-assisted customer onboarding and identity capture

- Added additive migration `a3b4c5d6e7f8_admin_assisted_customer_capture.py` for customer provenance, activation token purpose, document side/source metadata and secure capture sessions.
- Added admin-assisted customer creation with single-use activation links, incomplete-onboarding filtering and audit provenance.
- Added backend-enforced customer camera-only identity capture while preserving supporting-document uploads.
- Verification: Python compile, frontend production build and git whitespace checks passed; focused backend tests are being run after the migration/test adjustments.

# 2027-01-02 - Automated communication worker and dashboard health

- Added supervised communication-worker startup for development and deployment, with database lease, heartbeat, restart recovery and durable email-outbox processing.
- Added automatic repayment, due-today, overdue, birthday and approved special-day rule evaluation with idempotency and authoritative pending-payment rechecks.
- Reworked Communication Management to show real worker status, scheduler health, last check, next evaluation, failures, emergency pause and rule state; removed the normal manual worker action.
- Verification: communication/email/welcome tests `14 passed`; disabled Property/Thrift guards `2 passed`; frontend lint/build passed; Alembic current `d6e7f8a9b0c1`; full backend run `48 passed, 1 skipped, 3 broad-regression failures`.
