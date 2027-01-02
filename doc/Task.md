# Task Tracker — Lending Platform

Status legend: `[ ]` pending/unverified; `[x]` completed with recorded evidence. Add status BLOCKED/IN PROGRESS and evidence inline when actual work starts. No implementation task is marked complete by this documentation pack. Do not start production or reuse source without agreed rights. Read AGENTS.md and rules.md.

## 2027-01-01 - Dark mode redesign and brand colour standardisation
- [x] DARK-01 Replaced the legacy dominant emerald dark-mode surfaces with the Atbridge Midnight navy token system across public, authentication, customer and admin shells while preserving light mode, status colours, theme persistence and financial behaviour.
- [x] DARK-02 Added dark-mode logo visibility handling using the supplied white-background logo backing where transparent navy lettering would otherwise lose contrast; no logo recolouring or inversion was introduced.
- [x] DARK-03 Updated shared compatibility rules for older slate/emerald utility classes, registration styling, active navigation surfaces and brand documentation.
- Evidence: frontend `npm.cmd run lint` passed; production build passed after one transient Vite `EPERM` retry; focused backend Property/Thrift/Module Management tests passed 11; Alembic upgrade passed; Chrome checks at 1440px, 768px and 390px showed midnight tokens, no horizontal overflow and persistent theme switching. Full backend suite reached 24 passed before the existing onboarding integration test exceeded the 120-second command limit.

## 2027-01-01 - Corporate website content and brand integration
- [x] UX-01 Corporate website content and brand integration. Official profile-backed Home, About, Services, How It Works, FAQ and Contact routes use supplied logo assets and centralized static content; CMS/content administration is deferred by decision.

## 2026-12-24 - Individual and rotational thrift management
- [ ] THRIFT-01 Additive thrift package, account, group, schedule, contribution, allocation, payout and default records. IN PROGRESS: models and migration `z2a3b4c5d6e7` are implemented; PostgreSQL validation remains pending.
- [ ] THRIFT-02 Permission-checked admin/customer APIs for package publication, enrolment, contribution verification, rotation allocation and payout lifecycle. IN PROGRESS: implemented and covered by focused SQLite API tests; accounting chart-of-accounts mapping and full browser UAT remain.
- [ ] THRIFT-03 Admin and customer navigation and operational screens. IN PROGRESS: routes and responsive first-pass screens are wired; detailed reports, member search and assisted-enrolment form remain to be expanded.
- Evidence: `backend/tests/test_thrift.py` passed 2 tests; frontend lint/build passed; SQLite Alembic upgrade reached `z2a3b4c5d6e7` without resetting records.

## 2026-12-24 - Module management completion audit
- [x] Fixed SQLite migration compatibility at `c4e8b0a1d6f2` with named foreign keys and dialect-specific batch recreation; the existing smoke database was not reset.
- [x] Reconciled stale dependencies and preserved active-loan, repayment and settlement servicing while new lending is paused.
- [x] Extended central enforcement across relevant KYC, lending, offer, credit, recovery, repayment, settlement and interest-adjustment endpoints.
- [x] Added eight-second availability polling, focus/visibility refresh and Super Admin visibility of disabled modules.
- Verification: backend `py -m pytest -q` -> 25 passed, 1 skipped; frontend lint/build passed. Isolated SQLite upgrade reaches `y1z2a3b4c5d6`; PostgreSQL and browser acceptance remain pending.

## 2026-12-21 - KYC Management completion
- [x] Database-backed KYC queue with status summaries, search and pagination.
- [x] Dedicated KYC review page with checklist progress, reviewer assignment and audited decisions.
- [x] Supporting document preview/review actions with replacement reasons.
- [x] Configurable KYC requirement records and additive migration.
- [ ] Institution-approved category policy, external verification providers, branch-scoped review rules and production document scanning remain release configuration work.

## Phase 0 — Discovery
- [ ] DISC-01 Confirm code rights, dedicated application scope, client separation and handover (D01).
- [ ] DISC-02 Confirm priorities, onboarding mode, initial customer categories and operating model (D02–D03).
- [ ] DISC-03 Agree interest method/rate basis, money rounding, loan rules, affordability, fees, allocation order, approval limits and adjustment policy (D04/D07).
- [ ] DISC-04 Confirm repayment/disbursement model, payroll agreements and provider access (D05–D06).
- [x] DISC-05 Inventory actual repository, dependencies, existing functionality, migrations, environments and tests; document verified gaps. Evidence: 2026-12-10; root had empty frontend/backend scaffolds, UI archive contained the React prototype, no Git metadata was present, Node 24/Python 3.14/PostgreSQL 18 were detected, and PostgreSQL credentials were not available for a safe connection test.
- [ ] DISC-06 Agree scope, regulatory/security review, hosting, role matrix, branding and release constraints (D08–D11).

## Phase 1 — Foundation (after relevant discovery approval)
- [ ] FND-01 Establish authorised repo, isolated environment, placeholder env config, CI checks and safe synthetic fixtures. IN PROGRESS: no Git repository or source-rights confirmation was available in the workspace.
- [ ] FND-02 FastAPI health/readiness, typed settings, structured redacted logs, SQLAlchemy/PostgreSQL and Alembic; migration smoke and upgrade checks. IN PROGRESS: API, SQLAlchemy models, Alembic revisions through `8d5e1f2a6b33` and fresh SQLite smoke verification are complete; PostgreSQL migration verification remains blocked by credentials.
- [x] FND-03 React/TS/Vite routes, reusable design tokens/components, responsive layout, light/dark, error/empty/loading states. Evidence: supplied prototype integrated; `npm.cmd run lint` and `npm.cmd run build` passed.
- [ ] FND-04 Users, staff membership, roles/action permissions and resource scope; enforce backend authorization and negative tests. IN PROGRESS: seeded permission catalog, system roles, departments, staff profiles and protected role-assignment APIs are implemented; full permission-aware UI and scope delegation remain.
- [ ] FND-05 Password auth (Argon2id), server-revocable cookie sessions, expiry/rotation, CSRF, rate limits, logout; separate customer/staff access; NO OTP. IN PROGRESS: Argon2id, HttpOnly sessions, CSRF, logout and separate staff login are implemented; rate limiting and password reset delivery remain.
- [ ] FND-06 Expiring single-use reset link and secure recovery flow; production delivery remains blocked until approved email provider works. IN PROGRESS: hashed 30-minute single-use tokens, session revocation and reset tests implemented; email delivery is not configured.
- [ ] FND-07 Append-only audit events, correlation IDs and read-only audit viewer foundation; test redaction and unauthorized access. IN PROGRESS: append-only event model, critical workflow events and a role-protected read-only viewer endpoint exist; correlation IDs and immutable database policy remain.
- [ ] FND-08 Private document upload/storage and permission-checked download; validation and safe test fixtures. IN PROGRESS: PDF/JPEG/PNG, filename sanitisation, 10 MB limit, private storage, ownership checks and metadata listing/download are implemented and covered by API tests; malware scanning and object storage remain release dependencies.

## Phase 2 — Public website & onboarding
- [ ] UX-01 Design system and Stitch prototype; public website/home, products, about, how-it-works, FAQ, contact and legal placeholders.
- [ ] UX-02 Product-based calculator estimates (depends on DISC-03; label simulated figures until server quote implemented).
- [ ] UX-03 Customer and staff login, registration, recovery, session/error states; no OTP. IN PROGRESS: password-based customer registration/login, staff login, session resume and the seven-step onboarding UI are API-connected; unauthenticated onboarding entry no longer redirects on its expected 401 state; recovery delivery and browser acceptance remain. Evidence: 2026-12-21 frontend typecheck and production build passed.
- [ ] CUS-01 Customer registration, duplicate detection, self-service/staff-assisted onboarding, save/resume, document uploads, review and submit. IN PROGRESS: seven-step account/personal/employment/financial/identity/document/family/review flow, server-side draft resume, Nigerian reference data, duplicate identity checks, encrypted sensitive fields, conditional document requirements, audit events and submission state are implemented and covered by API tests; staff-assisted UI, notifications, malware scanning, PostgreSQL and browser acceptance remain.
- [ ] CUS-02 Customer profile and dashboard shell, status and own-record access tests. IN PROGRESS: authenticated customer dashboard now fetches own loans, disbursements, repayments, onboarding progress and applications from the API; wallet, savings, thrift, notifications and browser acceptance remain.
- [ ] ADM-01 Staff/admin shell, role-specific dashboards and directory/customer detail with masked sensitive values. IN PROGRESS: admin customer Actions menu, database-backed detail payload, 13 detail tabs, protected edit, suspend/activate, reversible archive/restore and audit events are implemented; document preview/download, full staff permission matrix and browser acceptance remain.

## Phase 3 — Core lending
- [ ] KYC-01 Verification cases, configurable requirements, manual review/evidence where permitted; not-configured provider status.
- [ ] LND-01 Loan products, versioned terms, rate basis/method, fees, limits, eligibility, frequencies; test existing loan isolation. IN PROGRESS: database-backed product configuration, lifecycle status actions, immutable version snapshots, fee/eligibility/security configuration storage and protected dedicated-page admin UI are implemented; policy approval remains.
- [ ] LND-02 Decimal calculation engine, schedule quotes and affordability tests using approved rules. IN PROGRESS: Decimal flat/reducing-balance quote engine, monthly schedules and rounding tests exist; finance has not approved the rate basis or affordability policy.
- [ ] LND-03 Loan applications, supporting documents, status timeline, staff review and customer tracking. IN PROGRESS: customer draft save/resume/submit, ownership isolation, status history, correction request/resubmit, notifications and protected admin list endpoints are implemented; full document-per-product workflow and timeline UI remain.
- [ ] LND-04 Credit assessment, income/commitments, credit enquiry interface, documented decision and exceptions.
- [ ] LND-05 Role/permission-based loan approvals, rejection/return and audit. IN PROGRESS: individual personnel assignment and separate application-interest approval were removed; forwarding moves applications to `pending_approval`, and users with `loan_approvals.approve` may approve. Historical assignment fields remain for compatibility; active-loan interest adjustments retain their separate control.
- [ ] LND-06 Offer letters, immutable versions and acceptance; test revised offer and invalid transition. IN PROGRESS: persisted offer version, acceptance and disbursement gate exist; document/PDF generation and revised offers remain.
- [ ] LND-07 Collateral/guarantors and required pre-disbursement checks.

## Phase 4 — Financial operations
- [ ] FIN-01 Chart of accounts, balanced double-entry journals and posting matrix approved by finance; append-only postings/reversals and invariant tests. IN PROGRESS: configurable account tree, balanced/idempotent system postings, controlled manual journals, versioned mappings, period controls and live admin ledger screen exist; finance approval, reversal workflow and institution codes remain.
- [ ] FIN-02 Authorised disbursement, proof/confirmation and activation; transactional idempotency, concurrency and failure tests. IN PROGRESS: accepted-offer gate, unique references/idempotency and loan activation exist; provider evidence and concurrency testing remain.
- [ ] FIN-03 Versioned repayment schedules, allocations, arrears and customer statements; preserve historic amounts. IN PROGRESS: schedule rows, version number and interest-first allocation exist; arrears/statements remain.
- [ ] FIN-04 Repayment recording, proof review, receipts, reconciliation and reversals; test full/partial/duplicate payments. IN PROGRESS: confirmed partial repayment, receipt reference and duplicate idempotency behavior are tested; proof/reconciliation/reversal remain.
- [ ] ADJ-01 Interest adjustment search, preview and draft; before/after and remaining-schedule calculation using approved policies. IN PROGRESS: server proposal records before/after interest and remaining balance with idempotency.
- [ ] ADJ-02 Independent approval, reason, effective date, revised agreement/acceptance where required, stale preview and status gates. IN PROGRESS: separate approver and status gates are enforced and tested; effective-date scheduling and revised acceptance remain.
- [ ] ADJ-03 Apply exactly once to selected loan, version terms/schedules, ledger postings, audit and customer notice; test no impact on other loans or historical payments. IN PROGRESS: separate accountant application, schedule version increment, balanced delta journal and audit are tested; customer notice and cross-loan regression fixture remain.
- [ ] FIN-05 Loan settlement/closure, authorized correction and collateral release; outstanding/ledger reconciliation. IN PROGRESS: database-backed settlement snapshots, verified zero-balance auto-finalization, legacy reconciliation action, policy-versioned quotation foundation, refund/collateral workflow records, customer/admin statement downloads, approved-template clearance-letter generation, reopen audit and permission checks are implemented; institution policy approval and formal ledger reconciliation remain. Evidence: `doc/LoanSettlement.md`, `doc/AccountingAndGeneralLedger.md`, 2026-12-22 local migration/build/tests.

## Phase 5 — Operational modules
- [ ] OPS-01 Agents, scoped customer assignment, collections, remittance and reconciliation. IN PROGRESS: unified staff-linked collection profiles, granular collection permissions, assignment-scoped dashboard/routes, existing repayment-engine recording, receipt access and remittance self/over-remittance safeguards are implemented; branch master, evidence storage, full reconciliation and browser UAT remain.
- [ ] OPS-02 Overdue/default rules, recovery notes, follow-up, restructuring and waivers with approval.
- [ ] PAY-01 Local government/departments, employee/payroll records, validated bulk CSV/XLSX import and duplicate/error report.
- [ ] PAY-02 Salary verification and affordability; authorised deduction schedules/remittances and reconciliation if selected (requires client agreement).
- [ ] RPT-01 Customer, loan, KYC, collection, arrears, agent and audit reports; permission-scoped filters and export. IN PROGRESS: permission-scoped loan summary and loan statement endpoints exist; filters and CSV/PDF/XLSX exports remain.
- [ ] RPT-02 Financial reports from ledger: trial balance, P&L, balance sheet and cash flow per approved accounting rules. IN PROGRESS: live ledger overview and account balances are exposed; formal statement presentation remains blocked on approved account classifications and mappings. Evidence: `doc/FinancialReporting.md`.
- [ ] NOT-01 In-app notification centre, templates, scheduled reminders and delivery history; no real sends without approval.
- [ ] ADM-02 Staff/department/role management, approval levels, branding, audit and configuration history. IN PROGRESS: staff profiles, departments, configurable multiple-role UI, collection-profile linking and protected management endpoints are implemented; branch transfer policy, delegation scope and full staff creation UI remain.

## Phase 6 — Integration (parallel as authorised)
- [ ] INT-01 Provider adapter contracts, secure settings, outbox/retries, sandbox fixtures, Not Configured defaults and signed webhook replay protection.
- [ ] INT-02 Approved KYC/bank verification provider, real sandbox results and failure handling.
- [ ] INT-03 Credit bureau enquiries and reporting/correction/submission status, approved submission schedule and reconciliation.
- [ ] INT-04 Approved payment/bank transfers and/or debit mandates; uncertain outcome and duplicate confirmation tests.
- [ ] INT-05 Employment/payroll API if available; approved manual/file alternative only if permitted.
- [ ] INT-06 Email/SMS provider and reset-link delivery; optional WhatsApp later if approved.

## Phase 7 — Release and handover
- [ ] QA-01 PostgreSQL fresh/upgrade, finance, RBAC, ownership, CSRF/session, concurrency and security regression tests; frontend typecheck/lint/test/build. IN PROGRESS: 11 backend tests including product lifecycle, application drafts/notifications, role/permission access and same-officer approval coverage, frontend typecheck/lint and production build pass; PostgreSQL and concurrency verification remain blocked/unverified.
- [ ] QA-02 Browser acceptance per role and end-to-end workflow using synthetic accounts. Document exact URLs, expected result and evidence. IN PROGRESS: shared admin/customer dashboard scrolling correction is implemented; manual browser acceptance remains required at 90%, 100% and 125% zoom.

### 2026-12-11 — Dedicated loan-management slice
- LND-01/LND-03: dedicated admin routes were added for loan overview, products, product create/edit/details, applications and approvals. Product configuration remains database-backed and uses existing version snapshots and lifecycle APIs.
- Activation investigation: the source already had `POST /api/v1/admin/loan-products/{product_id}/activate`; the observed 404 came from a stale Uvicorn process that predated the route. The live backend was restarted and the route was verified through OpenAPI; the frontend now prevents duplicate lifecycle clicks.
- Backend lifecycle validation now rejects invalid transitions and incomplete activation configuration with 409/422 responses.
- Verification: `python -m pytest -q` -> 11 passed; `npm.cmd run lint` -> passed; `npm.cmd run build` -> passed with the existing large-chunk warning. Browser acceptance and PostgreSQL credentials remain outstanding.
- [ ] QA-03 Independent security/code review, privacy/regulatory and provider readiness assessment; resolve critical findings.
- [ ] REL-01 Client-controlled staging, production configuration, secret rotation, backup/restore drill, monitoring, recovery runbook.
- [ ] REL-02 Written launch sign-off and authorised deployment; verify health and critical smoke checks without live financial mutations.
- [ ] REL-03 Source/repository handover per agreement, secure credentials, installation/deployment docs, knowledge transfer, support/warranty terms.

## Task evidence template
Task ID / date / status / dependency or blocker / changed files / actual test command and result / migration evidence / local URL and safe demo access / browser checklist and expected results / acceptance status / next task. Update memory.md and changelog.md when completing meaningful work. Never mark complete on mock-only success if production integration is required.

### 2026-12-13 - Role-based loan review and shared approval queue
- LND-03/LND-05: removed individual personnel assignment from the application review UI and API actions; review access is now determined by seeded role permissions. Existing assignment columns and historical records are preserved for compatibility.
- Application review now saves an adjusted interest rate directly for that application, records the authenticated actor and reason, and does not require a second interest-adjustment approval endpoint.
- Forwarding moves an application to `pending_approval`; the shared `/admin/loan-approvals` queue reads only that database status. Approval and rejection require `loan_approvals.approve` and `loan_approvals.reject` respectively, and the same authorized officer may complete the workflow.
- Added `/api/v1/auth/me` permission payloads, approval queue/count endpoints, permission-aware admin sidebar entries and stable approval notifications.
- Verification: `backend` `python -m pytest -q` -> 11 passed; `frontend` `npm.cmd run lint` -> passed; `frontend` `npm.cmd run build -- --configLoader runner` -> passed. PostgreSQL, browser acceptance and concurrency verification remain outstanding.

### 2026-12-13 - Permanent Loan Management visibility and Super Admin access
- Root cause: the sidebar treated the effective permission list as the only source of truth and could hide Loan Management when permission hydration returned an empty/legacy response. Backend role checks also lacked a centralized unconditional `super_admin` rule when role-permission rows were present.
- Added trusted backend Super Admin handling to `require_roles`, `has_permission` and effective permission calculation. Auth responses now include `is_super_admin` and `permissions`.
- Added a shared frontend authorization utility using the trusted backend role/permission response. Loan Management remains visible independently of dashboard statistics, application counts, queue contents or assignment state.
- Approval-count refresh is independent from dashboard loading and responds to loan workflow events; the badge is hidden only when the count is zero.
- Verification: Super Admin regression assertions added; backend and frontend checks remain required after the final patch.

### 2026-12-13 - Forwarded applications visible in the approval queue
- LND-05/LND-03: corrected the shared approval queue to return all approval-stage records, while the default Pending filter and sidebar badge remain limited to `pending_approval` and legacy `awaiting_approval` records.
- Forwarding is idempotent when the application is already awaiting approval; the existing persisted state is returned without duplicate workflow history or notifications.
- The frontend now loads the approval response independently from optional customer/product enrichment, reports queue API failures explicitly, and no longer uses a product-specific empty-state message.
- Verification: `backend` `python -m pytest -q` -> 11 passed; `frontend` `npm.cmd run lint` -> passed; `frontend` `npm.cmd run build -- --configLoader runner` -> passed. PostgreSQL and manual browser acceptance remain outstanding.

### 2026-12-13 - Applicant name fallback in approval queue
- The approval queue now resolves the applicant from the authorized customer directory when a legacy or stale application response does not include its nested applicant summary, so real customer names are shown instead of numeric customer placeholders.
- Verification: `frontend` `npm.cmd run lint` -> passed; `frontend` `npm.cmd run build -- --configLoader runner` -> passed; the live API returned the expected applicant summary for the reported application.

### 2026-12-13 - Product names in loan application tables
- Loan application tables now resolve missing product names from the saved product record instead of showing only `Product #<id>`.
- Verification: `frontend` `npm.cmd run lint` -> passed; `frontend` `npm.cmd run build -- --configLoader runner` -> passed.

### 2026-12-13 - Approval queue column cleanup
- KYC, forwarding actor and applied date were removed from the approval queue table and added to the application review details, keeping the queue focused while preserving reviewer context.
- Verification: `frontend` `npm.cmd run lint` -> passed; `frontend` `npm.cmd run build -- --configLoader runner` -> passed.

### 2026-12-13 - Applicant information in loan management
- LND-03/LND-05: added bounded-query applicant summaries to admin loan application, product application and approval queue responses, including real customer reference, name, contact, account/KYC/onboarding state, product name and forwarding actor.
- The application review page now loads the existing customer detail record and exposes overview, personal, employment, financial/bank, KYC, documents, kin/guarantor and loan-history tabs, with masked sensitive values and a working customer-profile link.
- Loan tables now display applicant initials, customer reference, product, interest and KYC status; application history includes the responsible actor where recorded.
- Verification: `backend` `python -m pytest -q` -> 11 passed; `frontend` `npm.cmd run lint` -> passed; `frontend` `npm.cmd run build -- --configLoader runner` -> passed. PostgreSQL and manual browser acceptance remain outstanding.

### 2026-12-13 - Customer Loan Centre navigation and dedicated pages
- LND-07: Added a database-backed customer Loan Centre with dedicated routes for the overview, available products, product details, applications, offer letters, active loans, repayment schedule/history and loan history.
- Reused existing customer product, quote, draft, submission, offer, acceptance and loan APIs; no customer-facing loan figures are fabricated by the new pages.
- Added an expandable Loans sidebar section and changed customer loan navigation to canonical `/customer/...` URLs while retaining compatibility with legacy `/dashboard/loans` paths.
- Added customer application details with status history, product detail and application submission views, plus responsive tables/cards for repayment and loan records.
- Verification: `frontend` `npm.cmd run lint` -> passed; `frontend` `npm.cmd run build -- --configLoader runner` -> passed; `backend` `python -m pytest -q` -> 11 passed. Manual browser acceptance at 60%, 90%, 100% and 125% zoom remains required.

### 2026-12-13 - Dynamic loan offer letter
- [x] Extract the supplied offer-letter PDF structure without copying its lender-specific commercial terms.
- [x] Generate a structured, database-backed PDF snapshot after authorized approval.
- [x] Store offer documents privately with a SHA-256 digest and immutable source snapshot.
- [x] Add authenticated customer view/download controls and preserve customer acceptance before disbursement.
- [x] Document the mapping and policy confirmations required before live contractual use.
- [ ] Obtain Atbridge legal/compliance approval and configure live company identity, signatory, clauses and validity.

### 2026-12-13 - Customer offer preview and electronic acceptance
- [x] Add embedded authenticated PDF preview with page navigation, zoom, fullscreen, download and print controls.
- [x] Add typed-name and drawn-canvas signature methods with customer-name validation and private signature-image storage.
- [x] Record offer/version/hash/declaration/signature method/acceptance reference/timestamp in the backend.
- [x] Generate a separate accepted PDF while preserving the original issued PDF.
- [x] Prevent preview-only acceptance from unlocking production disbursement.

### 2026-12-19 - Credit assessment and risk advisory engine
- Added configurable customer categories, assessment templates, assignments, immutable assessment snapshots and review/override audit records.
- Loan submissions now automatically create a database-backed assessment. Authorized staff can run and recalculate assessments from the admin dashboard.
- Added transparent income, obligations, affordability, KYC/document and overdue-loan analysis using Decimal values without double-counting outstanding principal.
- Added assessment summaries to loan review and required an explicit reason when a published policy returns a conditional or negative recommendation and an approver proceeds.
- Verification: backend `python -m pytest -q` -> 13 passed; frontend `npm.cmd run lint` -> passed; frontend `npm.cmd run build -- --configLoader runner` -> passed; Alembic upgrade -> passed.
- Outstanding before production: institution-approved scoring thresholds/templates, PostgreSQL migration verification, provider adapters and browser UAT.
### 2026-12-11 — Simplified product setup and lending workflow
- LND-04: Replaced the mandatory nine-step create-product wizard with a single-page form. Product duration is captured in days, with explicit interest period, repayment frequency, optional processing fee and collapsed advanced settings.
- LND-05: Added persistent day-based product/application terms, application-specific proposed/approved interest rates, reason and maker-checker actor fields, plus server-side recalculation before offer issuance.
- LND-06: Connected customer offer review/acceptance and the admin accepted-offer disbursement queue to the existing FastAPI lending endpoints. Disbursement remains blocked until customer acceptance.
- Verification: backend `python -m pytest -q` -> 11 passed; frontend `npm.cmd run lint` -> passed; frontend `npm.cmd run build` -> passed. Browser visual acceptance and PostgreSQL upgrade verification remain required.

### 2026-12-19 - Credit assessment configuration and independent assessment completion
- Added additive migration `n0o1p2q3r4s5_credit_assessment_configuration.py` for versioned configuration records and assessment-template configuration sections.
- Added searchable independent customer assessment with general and proposed-loan modes, plus customer profile/loan context and review history in the immutable result payload.
- Added draft-first category CRUD, template lifecycle actions (edit/duplicate/publish/archive/unpublish), default assignment conflict handling, and dedicated scoring, risk, eligibility, advisory, verification and policy configuration routes.
- Added granular credit-assessment permissions and preserved the advisory-only loan approval override workflow.
- Verification: backend `python -m pytest -q` -> 13 passed; `python -m alembic upgrade head` -> passed; frontend `npm.cmd run lint` -> passed; frontend `npm.cmd run build -- --configLoader runner` -> passed. PostgreSQL integration and browser UAT remain unverified.

### 2026-12-20 - Unified staff and collection operations
- Added additive migration `q3r4s5t6u7v8_unified_collection_staff.py` and `CollectionAgentProfile`, linking collection responsibility to existing staff accounts without duplicate credentials.
- Added granular `collections.*` permissions, initial configurable operational roles, collection-agent stale-permission reconciliation, assignment scope checks, agent-held remittance safeguards and self-verification prevention.
- Added responsive collection workspace URLs under `/admin/collections/*`, staff role management at `/admin/staff`, and API-backed dashboard, assigned-customer, history and receipt views.
- Verification: `python -m alembic upgrade head` -> passed on local SQLite smoke database; `python -m pytest -q` -> 14 passed; `npm.cmd run build` -> passed with the existing large-chunk warning. PostgreSQL, browser UAT, branch master and accounting mapping verification remain outstanding.
### 2026-12-21 - Restore Super Admin Loan Management navigation
- Root cause: sidebar rendering depended on the permission-filtered navigation list while the authenticated user permissions were being hydrated, allowing the entire Loan Management section to disappear for the trusted Super Admin.
- Fixed the frontend authorization flow with an explicit active Super Admin override and normalized role matching.
- Verification: frontend type-check and production build pass; backend authorization remains enforced independently.
### 2026-12-21 - Correct pending Loan Applications sidebar badge
- Root cause: the Loan Applications navigation badge was bound to `loan-approvals/count`, which only counts `pending_approval` and `awaiting_approval` records.
- Added a database-backed application count covering all statuses treated as pending by the Loan Applications page.
- Verification: frontend lint/build and backend regression tests required after this patch.
### 2026-12-21 - Prevent demo customer directory flash
- Root cause: the customer page used `INITIAL_CUSTOMERS_LIST` whenever the server response was temporarily empty, so mock data appeared before the real directory.
- Removed that fallback and added database loading/empty states.
- Verification: frontend lint and production build required after this patch.
### 2026-12-21 - Restore visible pending application badge
- The badge was blank when the new count request failed before the backend reload completed.
- Added a safe list-based fallback so the badge returns without showing an unrelated approval count.
### 2026-12-21 - Live customer directory updates
- Added database refresh on page entry, window focus and a 10-second polling interval.
- Added a manual refresh control for immediate customer registration visibility.

### 2026-12-22 - Registration and onboarding reference redesign
- Reworked the existing `/register` presentation into the approved two-column onboarding layout while retaining the seven-stage API workflow and conditional fields.
- Step 1 now contains account creation only; later stages retain save/resume, with passwords excluded from onboarding drafts.
- Verification: `npm.cmd run lint` -> passed; `npm.cmd run build` -> passed with the existing large-chunk warning.
### 2026-12-22 - Registration action sizing refinement
- Reduced the primary registration action to a content-sized desktop button with a clearer label, while retaining full-width touch sizing on mobile.
- Revalidated frontend lint and production build after the refinement.
### 2026-12-22 - KYC pending badge count
- Added a lightweight permission-protected KYC summary endpoint and wired it to the admin navigation badge and KYC summary cards.
- Verification: `python -m pytest tests/test_kyc_management.py -q` -> 3 passed; frontend lint and production build passed.
### 2026-12-22 - KYC badge state synchronization
- Connected the confirmed KYC page summary back to the sidebar state, added refresh-on-focus/interval/status-change behavior, and applied the global branch scope.
- The badge now hides only for a confirmed zero count and never displays a dash as a successful response.
### 2026-12-22 - KYC badge compact sizing
- Reduced the pending-count badge typography and padding so large counts fit neatly beside the KYC Management label.

### 2026-12-22 - Operational loan recovery module
- [x] Added additive recovery case, activity and promise tables with Alembic migration `u7v8w9x0y1z2_recovery_operations.py`.
- [x] Added protected overdue queue/detail APIs. Overdue balances are derived from active-loan instalments whose due date has passed and whose confirmed allocations leave an unpaid balance; pending/unverified repayments do not reduce arrears.
- [x] Added automatic idempotent case opening and resolution when the derived overdue state changes, with branch scope enforcement and recovery permissions.
- [x] Replaced the `/admin/loan-recovery` placeholder with a live dashboard, ageing chart, filters, overdue queue, case drawer, follow-up notes and promises to pay.
- [ ] Institution policy still needs to approve grace periods, default thresholds, penalty rules, escalation SLAs, restructuring, waivers, legal recovery and expense workflows before those controls are enabled. The current module does not invent or post those financial rules.
- Verification: `python -m alembic upgrade head` passed; `python -m pytest -q` passed (17 tests); `frontend` `npm.cmd run lint` passed. Vite build was blocked by an environment `EPERM` while creating its temporary config file; browser UAT remains required.

### 2026-12-22 - KYC queue performance and badge stability
- [x] Replaced per-customer KYC queue payload construction with bulk review, check, document and reviewer reads. The queue no longer creates missing review/check records while listing customers.
- [x] Removed the duplicate KYC summary request from the queue page; the queue response is now the single source for its summary cards.
- [x] Preserved the last confirmed sidebar badge count through transient errors and aborted refreshes, instead of clearing it and making the badge disappear.
- Verification: direct local bulk-payload benchmark processed 856 customers in 0.925 seconds; `python -m pytest -q` passed (17 tests); frontend lint and Vite production build passed.

### 2026-12-22 - Loan Recovery runtime route fix
- [x] Added an explicit `/api/v1/admin/loan-recovery/summary` route before the numeric case-detail route so summary requests cannot be parsed as a case ID.
- [x] Restarted the stale local backend listener on port 8000; the live OpenAPI now exposes the recovery queue, summary, detail and action endpoints.

### 2026-12-22 - Compact loan approval queue layout
- [x] Reduced approval queue table typography, letter spacing and cell padding for a denser scan-friendly layout.
- [x] Removed the approval-only table's forced minimum width, added a fixed table layout and truncated long values so the queue fits without a bottom scrollbar.
- Verification: frontend `npm.cmd run lint` passed; Vite production build passed with the existing large-chunk warning.

### 2026-12-22 - System audit and production-readiness controls
- [x] Added `doc/SystemAudit.md`, `doc/SecurityAudit.md`, `doc/AccountingConfiguration.md`, `doc/FinancialStatementConfiguration.md`, `doc/PostgreSQLValidation.md`, `doc/BackupAndDisasterRecovery.md`, `doc/DeploymentGuide.md`, `doc/UserAcceptanceTesting.md`, `doc/EndToEndTesting.md` and `doc/ProductionReadiness.md`.
- [x] Added accounting readiness, GL integrity and derived trial-balance endpoints plus `/admin/accounting/settings` navigation.
- [x] Added a non-null journal source uniqueness index and production configuration guards for PostgreSQL, secure cookies and field encryption.
- [x] Improved bank reconciliation suggestions with reference/customer/loan/date/amount scoring and manual amount validation.
- Verification: backend `python -m pytest -q` -> 20 passed, 1 PostgreSQL-only test skipped; Alembic upgrade -> passed on SQLite smoke DB; frontend lint/build -> passed. PostgreSQL, backup/restore, provider sandboxes and browser UAT remain outstanding.

### 2026-12-22 - PostgreSQL and staging preparation
- [x] Confirmed local PostgreSQL 18.4 installation/service availability without exposing or guessing credentials.
- [x] Added isolated PostgreSQL validation, custom-format backup, hash verification and restore scripts with production-target refusal checks.
- [x] Added staging environment templates, migration/data-validation guidance, institutional handover checklist, external integration readiness and production release checklist.
- [x] Added a PostgreSQL-only concurrent journal-source uniqueness test and password-reset request throttling.
- Verification: PostgreSQL authentication/migration execution remains pending; local regression and frontend checks must be rerun after this phase.

### 2026-12-24 - Dynamic module management and feature control

- [x] Added the additive module registry, parent hierarchy, dependency table and module configuration history with idempotent startup seeding.
- [x] Added Super Admin-only registry APIs with protected-module rules, reason-required changes, audit events, optimistic versions and atomic bulk updates.
- [x] Added effective admin/customer availability evaluation and representative backend enforcement for customer accounts, KYC, loan products, applications and approvals.
- [x] Added the Super Admin `/admin/settings/modules` screen and availability-aware admin/customer route guards.
- [x] Registered Interest Adjustment as disabled/partial so the retired placeholder cannot be presented as operational.
- Verification: focused `py -m pytest -q tests/test_module_management.py` -> 3 passed; frontend `npm.cmd run lint` -> passed; frontend `npm.cmd run build` -> passed with existing large-chunk warning; Python compile -> passed. The existing SQLite Alembic chain still stops at `c4e8b0a1d6f2` because of unsupported SQLite constraint alteration; PostgreSQL migration and browser UAT remain pending.

### 2026-12-25 - Property purchase lifecycle completion
- [x] Added property media records and authenticated media upload/serving endpoints.
- [x] Added pending/verified/rejected/reversed payment controls with idempotency, duplicate reference protection, balance calculation, private PDF receipts and statements.
- [x] Added instalment schedules, customer purchase detail history, document issuance, handover completion and gated sale finalisation.
- [x] Added additive migration `b1c2d3e4f5a6_property_completion.py` using SQLite-safe Alembic batch operations.
- Verification: isolated property migration and end-to-end test passed; frontend TypeScript/lint passed; production build passed on retry after a transient Vite temp-file EPERM. Full legacy regression run had 24 passed, 4 unrelated environment/fixture failures and 1 PostgreSQL-only skip; browser UAT and PostgreSQL validation remain outstanding.

### 2027-01-01 - Static corporate website and regression correction
- [x] Centralized official profile-backed public copy in `frontend/src/data/corporateContent.ts`; website CMS/content tables and publishing controls are explicitly deferred.
- [x] Applied supplied brand-kit assets to the public shell, favicon, authentication and portal entry points, with documented navy/lime tokens.
- [x] Corrected Property and Thrift regression fixtures so enabled workflow tests establish enabled module state without weakening `ensure_module_enabled`; added disabled-module endpoint tests.
- [x] Interactive desktop/tablet/mobile browser acceptance completed with Chrome DevTools mobile metrics. Captured and inspected Home at 1440px, 768px and 390px, Contact at 390px and FAQ at 768px; tested mobile navigation, FAQ expansion, light/dark toggle and no horizontal overflow across all public routes.
- Verification: frontend lint/build passed; focused Property/Thrift suite passed 7 tests; full regression passed 40 tests with 1 PostgreSQL-only skip; Alembic upgrade passed; public route matrix passed at 1440px, 768px and 390px.
# Communication Management completion slice (2027-01-01)

- Added additive communication preferences, templates/version history, rules, scheduled messages, channel history and idempotent rule runs.
- Added shared reminder classification from loan installments, customer preferences, in-app delivery and the existing transactional email outbox integration.
- Added `/admin/communication`, `/customer/communication`, RBAC permissions and `communication-management` module registration.
- Added a supervised `python -m app.communication_worker` service entry point; safe repayment rules are enabled for automatic in-app evaluation while live outbound email remains sandboxed until explicitly authorized.
- Verified local reference-data endpoints after restarting a stale API process: states, employment categories and banks all return HTTP 200.
# 2027-01-02 - Admin-assisted customer and identity capture

- [x] Added `SELF_REGISTERED`, `ADMIN_ASSISTED` and `LEGACY_UNKNOWN` provenance with responsible administrator and branch metadata.
- [x] Added secure, single-use customer activation links; administrators never receive or send plaintext customer passwords.
- [x] Added incomplete-onboarding directory and admin create/incomplete screens.
- [x] Added backend-enforced customer camera-only identity capture sessions and separate admin camera/file-upload endpoints with source, side, actor and version metadata.
- [x] Preserved conventional uploads for non-identity supporting documents and kept private authenticated document serving.
- [ ] Physical camera/device acceptance, provider-backed activation delivery and PostgreSQL migration execution remain environment-specific verification steps.
