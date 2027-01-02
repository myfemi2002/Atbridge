# Project Memory — Decision Register

This file is the durable project context for coding agents. It contains requirements and decisions, not credentials or customer records. Update it as work progresses; do not treat assumptions as confirmed facts.

## 2026-12-24 module management completion audit
- `c4e8b0a1d6f2` uses SQLite batch recreation for its foreign-key column additions; PostgreSQL retains direct column additions. A fresh isolated SQLite upgrade reaches the module-management head without a reset.
- Module seeding removes stale registry-managed dependency rows. Active loans, repayments and settled loans remain servicing-safe when new lending is paused; products, applications, approvals and disbursements follow the parent pause.
- The shared module guard covers relevant direct API reads, writes, workflow actions and downloads, while explicit permission checks remain responsible for 403 authorization responses.
- Availability refreshes on route changes, focus/visibility changes and an eight-second interval. Super Admin navigation remains visible for disabled modules.
- Interest Adjustment is operational but disabled by default; its existing workflows are registry-controlled and do not alter product defaults.

## 2027-01-01 Atbridge Midnight theme completion
- The default configurable theme now uses official Atbridge navy/lime light-mode actions and the approved midnight navy dark palette: `#0B1220`, `#0F192B`, `#152238`, `#1C2B42`, `#111C2E`, `#2548B8`, `#345BD0`, `#A8CF38`, `#F1F5F9`, `#A3B1C6` and `#2B3B53`.
- The existing client-side theme persistence and administrator theme editor remain in use; old locally stored Deep Emerald defaults are migrated to the new default, while intentional custom themes are preserved.
- Public, auth, customer and admin shells inherit semantic tokens. Legacy slate/emerald utilities are bridged in dark mode; semantic status colours remain distinct.
- The supplied horizontal logo has navy lettering and no approved reversed variant. Dark public header/mobile placements therefore use its supplied white-background asset backing; no CSS inversion or recolouring is used.
- Browser evidence is stored in `doc/acceptance-screenshots/`; frontend checks and focused backend regressions pass. The full backend suite still pauses at the existing onboarding integration test after 24 passed tests and requires a separate investigation.

## 2026-12-20 unified collection decision
- Collection agents operate through the existing staff/admin login and portal. Do not create a separate agent portal, mobile app, authentication flow or password store.
- Existing staff accounts can receive multiple roles through `UserRole`; collection-specific operational data belongs in `CollectionAgentProfile`.
- Collection permissions are granular under `collections.*`; assignment scope and financial checks are backend-enforced. Customer repayment posting and agent remittance remain separate financial events.

## Confirmed from project discussions
- Initial target: local government employees in Nigeria; lending must be extensible to other customers.
- Existing lending platform reportedly includes applications, approval, disbursement, repayment and collections. These have not been independently verified in this documentation exercise.
- Existing platform has no external API integrations, according to the developer. Proposed new integrations are not active by default.
- Existing platform is not for outright source-code sale. A dedicated application is required for the requested full-code handover; any reuse requires agreed rights. Client data stays in the client's environment; do not import prior client data.
- No OTP during or after registration or login for now. KYC is independent of authentication.
- Include individual loan interest adjustment with reason, versioned terms and financial/audit controls. For pre-disbursement applications, the adjustment is saved directly by an authorized reviewer; there is no separate personnel assignment or second interest-approval step. Active-loan repricing remains a separate controlled workflow.
- Include all 19 business modules in PRD.md. Repayments must not be hardcoded as daily; daily/weekly/monthly and salary-related workflows depend on product and business policy.

## Proposed design/technical defaults (not client approval)
- Temporary brand: FinServe; replaceable. Currency: NGN; locale en-NG; display timezone Africa/Lagos, store timestamps UTC.
- React/TypeScript/Vite, Python/FastAPI, SQLAlchemy/Alembic, PostgreSQL; modular monolith with separate background worker as needed.
- Default light mode, optional dark mode; navy/emerald palette; customer self-service and staff-assisted onboarding proposed.
- Separate customer and staff login, password-based sessions, password reset via expiring link. No OTP. Optional future MFA outside scope, subject to launch security requirements.
- Manual payment and verification pathways only where approved; no automatic claims of success. Provider adapter interfaces for later integration.
- Proposed 30-day defect warranty after formal handover; ongoing maintenance separately agreed. Not an executed contract.
- Manual browser acceptance by user after each milestone, backed by mandatory automated tests.

## Open decisions / dependencies
| ID | Decision required | Owner (proposed) | Impact |
|---|---|---|---|
| D01 | Dedicated build, allowed reuse, IP/licensing, handover and commercial scope | Client + developer | Before reuse/commitment |
| D02 | Confirm feature list, priority and first launch scope | Client | Roadmap and cost |
| D03 | Onboarding modes and required identity/employment documents | Client/compliance | Registration/KYC |
| D04 | Products, rate basis, interest method, rounding, fees, repayment allocation and affordability | Client/finance | Loan engine |
| D05 | Manual transfer vs direct debit vs payroll deduction; local government agreements | Client | Collections/disbursement |
| D06 | Verification, credit bureau, payments, email/SMS providers; authorised access | Client + developer | Integrations |
| D07 | Approval limits, adjustment limits, consent and restructuring policy | Client/compliance | Maker-checker |
| D08 | Hosting, data retention, backup objectives, security review and compliance obligations | Client + technical/compliance | Release gate |
| D09 | Branch/organisation boundaries and role assignment model | Client + developer | Access model |
| D10 | Branding, product name, contact info and messaging | Client | Public website |
| D11 | Password recovery delivery provider and any required stronger staff authentication | Client + security | Production login gate |

## Current implementation state
- 2027-01-02: Communication scheduling is owned by the supervised `app.communication_worker` process, not the frontend; its database lease and heartbeat prevent duplicate rule evaluation and recover stale ownership after restart. Repayment reminders re-read authoritative installment/payment state before dispatch, and pending verification holds a reminder. Local email remains sandboxed; live provider credentials, domain verification, webhook validation and consent review are still required before production activation.
- 2027-01-01: Added an incremental corporate website slice from the supplied Atbridge Technologies Limited profile. The public history router now supports `/about`, `/services`, `/how-it-works`, `/faq` and `/contact`; the home page uses the profile-backed vision, mission, values, services and responsible-lending copy; supplied logo/favicon assets are available under `frontend/public/brand`. Existing financial routes and contact persistence were preserved. Frontend lint/build passed; browser UAT, CMS/public-marketing flags and production approvals remain open.
- 2026-12-11: Added additive Phase 3/4 workflow foundations: database-backed loan product configuration and lifecycle/version snapshots; customer application drafts, status history, correction requests, resubmission and in-app notifications; seeded departments/roles/permissions, staff profiles and protected management endpoints. Customer loans now use the active database product catalogue for save/resume/submit flows, and admin Loan Management can create and operate product lifecycle actions. Backend tests pass 11; frontend lint/build pass.
- 2026-12-11: Added database-backed admin customer management actions and detail views. `GET /api/v1/admin/customers/{id}` aggregates onboarding, profile, documents, applications, loans, repayments, transactions, summary metrics and audit activity. Profile edits are permission-checked and audit logged; suspension revokes sessions; delete is reversible archive behavior that preserves financial history. Backend customer-management regression coverage now passes 9 tests; frontend lint/build pass.
- 2026-12-11: Moved admin Loan Management product creation into an accessible modal, expanded the approval queue to the full workspace width, added product management actions in a dedicated modal, and corrected admin sidebar navigation to update canonical paths such as `/admin/loans`. Product creation preserves validation, activates the saved product for immediate customer use, returns focus, confirms unsaved changes and locks background scrolling.
- 2026-12-10: The workspace was inventoried. `frontend/` and `backend/` were empty scaffolds, the supplied `ui_ux/untitled.zip` was readable and extracted to `ui_ux/extracted/` for inspection, and the React prototype was integrated into `frontend/`.
- 2026-12-11: Customer and admin dashboards now consume database-backed API aggregates. Customer dashboard responses include onboarding progress and owned applications; admin metrics include customer status, application status, active loans, confirmed disbursements/repayments, outstanding principal/interest, overdue/defaulted loans and interest income. Fabricated admin KPI charts and wallet/savings figures were removed. Backend `python -m pytest -q` passes 8 tests; frontend typecheck and production build pass.
- 2026-12-11: Fixed `GET /api/v1/admin/customers` response validation for legacy SQLite profiles with null onboarding fields by allowing nullable legacy values in the response contract. Direct authenticated smoke check returned 200 with 106 customer records.
- 2026-12-11: Added confirmed disbursement and repayment transaction rows to the admin dashboard API and connected the Recent Institutional Transactions table to that response. Authenticated smoke check returned 10 recent database transactions.
- 2026-12-10: Expanded backend lifecycle now includes Decimal product quotes, monthly schedules, staff initiation and independent approval, offer acceptance, disbursement, repayment allocation, balanced journal entries, staff creation/listing/status, manual KYC decisions, protected document uploads, persisted themes, contact submissions, loan statements, zero-balance settlement, loan summary reporting and hashed expiring password-reset tokens. Tests include onboarding/document metadata, public contact submission, maker-checker, ownership, idempotency, statement and ledger balance invariants.
- 2026-12-10: Live smoke checks passed on the refreshed current API/UI runtime: health/readiness/docs 200, `otp_enabled=false`, public product/quote, customer registration 201, expanded onboarding 200 and protected empty document listing 200. Frontend root returned 200.
- 2026-12-10: Phase 4 onboarding slice added seven-step React onboarding, server-side draft persistence, Nigerian states/LGAs/banks/employment references, customer reference generation, encrypted NIN/BVN/identity/bank fields with masked output, conditional government employment documents, next-of-kin/guarantor persistence, review/submit state, staff-assisted account creation and admin correction/review endpoints. Integration test covers save, logout/login resume and submission with KYC remaining pending.
- The runtime currently uses a local SQLite smoke database because PostgreSQL credentials were not supplied. PostgreSQL is configured as the target in `backend/.env.example` but has not been modified or verified. Current SQLite migration head is `3aea25ed4ba0`.
- Provisional implementation assumptions (not client approval): flat products treat the configured rate as full-term flat interest; reducing-balance products use monthly Decimal amortisation; repayments allocate interest before principal; schedules are monthly; disbursement/repayment journal postings use cash, loan receivable and interest income accounts. These must be approved before production.
- The project root has no Git metadata; source-rights/handover confirmation remains open. External KYC, bank/payment, credit bureau, payroll and messaging providers remain Not Configured.
- Next: obtain approved launch scope/financial policies/credentials, configure the production field-encryption key and PostgreSQL, finish product/application document and timeline UI, add wallet/savings/thrift ledgers, complete staff permission-aware UI and staff-assisted activation/password delivery, and complete concurrency/browser/security acceptance tests.

- 2026-12-22 audit: The repository now has a read-only accounting readiness/GL integrity surface at `/admin/accounting/settings`, scored bank-reconciliation suggestions, a partial unique journal-source index and production settings guards. Local evidence is 20 passed backend tests with one PostgreSQL-only concurrency test skipped, Alembic upgrade, frontend lint and build. PostgreSQL, backup/restore, provider sandbox, finance approval and browser UAT are still open; the release classification is NOT READY.
- 2026-12-22 stabilisation: PostgreSQL 18.4 is installed and accepting connections, but Atbridge credentials are unavailable; no PostgreSQL result is claimed. Added isolated validation/backup/restore scripts, staging templates, institutional and release checklists, a PostgreSQL-only concurrent journal uniqueness test, and password-reset throttling. The active SQLite smoke database was preserved.

- 2026-12-13: Simplified pre-disbursement loan review around role permissions instead of individual assignment. `pending_approval` is now the shared approval queue state; `/auth/me` exposes effective permissions, and the frontend hides loan navigation entries the current staff user cannot access. Same-user application approval is allowed when the user has the approval permission. Historical assignment columns remain only to preserve legacy data.
- 2026-12-13: Confirmed the active Super Admin account is `role=super_admin` and active in the local development database. Super Admin access is now a centralized trusted-role rule in backend authorization and is exposed as `is_super_admin` plus wildcard effective permissions. The frontend uses a shared authorization helper and never ties Loan Management visibility to operational record counts or dashboard-statistics success.
- 2026-12-13: The approval queue is now sourced from all approval-stage statuses (`pending_approval`, legacy `awaiting_approval`, `under_review`, `approved`, and `rejected`). Pending counts use only the two awaiting-approval states. Forwarding is idempotent, and queue rendering does not fail when optional product/customer enrichment is unavailable.
- 2026-12-13: Admin loan application responses include bounded-query applicant summaries rather than mock names or per-row customer requests. The review page reuses the existing admin customer detail endpoint for tabbed applicant review; identity and bank values remain masked and documents remain protected by the existing authenticated document endpoint.
- 2026-12-13: Approval-table applicant cells use the nested applicant summary first, then the authorized customer directory or customer-detail lookup for legacy/stale responses. This preserves real names and references without inventing identity data.
- 2026-12-13: Loan application product cells use the nested product name first and resolve the persisted product by ID when older responses omit that name.
- 2026-12-13: Approval queue tables remain focused on decision columns; KYC, forwarding actor and applied timestamp are shown on the application review page instead.
- 2026-12-13: Added the customer Loan Centre as dedicated database-backed pages. Canonical customer loan URLs are `/customer/loans`, `/customer/loan-products`, `/customer/loan-products/:productId`, `/customer/loans/apply/:productId`, `/customer/loan-applications`, `/customer/loan-applications/:applicationId`, `/customer/offer-letters`, `/customer/offer-letters/:applicationId`, `/customer/active-loans`, `/customer/active-loans/:loanId`, `/customer/repayment-schedule`, `/customer/repayment-history` and `/customer/loan-history`.
- 2026-12-13: Customer loan page data is loaded from existing product, quote, application, draft, offer and loan endpoints. The Loans sidebar is expandable and legacy `/dashboard/loans` navigation resolves to the new Loan Centre overview.

## Decision log
| Date | Decision | Status |
|---|---|---|
| 2026-12-09 | Consolidate lending requirements, no OTP and individual interest adjustment | Documented project baseline |
| 2026-12-09 | Adopt proposed modular architecture and phased design plan for review | Proposed |

## 2026-12-24 — Dynamic module management

- Added the additive module registry, dependency table and module history table. Registry seeding is idempotent and preserves existing operational settings.
- Super Admin module changes require a reason, use an optimistic version, write both module history and the existing audit event, and reject disabling protected modules.
- Effective availability combines portal support, portal flag, status, implementation readiness, parent/dependency state and existing admin permissions. Backend guards are used on core KYC, product, application, approval and customer dashboard operations.
- Interest Adjustment remains registered as a disabled partial module because its navigation was intentionally retired; it is not presented as an operational module.
- Evidence: `doc/ModuleManagement.md`; focused `tests/test_module_management.py` passed (3 tests); frontend lint and production build passed. Full SQLite Alembic upgrade remains blocked by the pre-existing `c4e8b0a1d6f2` constraint migration; PostgreSQL and browser acceptance remain outstanding.

## Update template
Date / task ID / actual change / decision or assumption / evidence (test, commit or document reference) / remaining blockers / next action. Never put credentials or real customer information here.

## 2027-01-01 - Corporate website finalization

- Corporate website copy is static by decision and is centralized in `frontend/src/data/corporateContent.ts`; financial products, rates, balances, customer data and module availability remain dynamic.
- The official `atbridge-brand-kit` remains the asset source. Runtime copies are under `frontend/public/brand`, and public brand tokens are declared in `frontend/src/index.css`.
- Property/Thrift regression failures were fixture-state failures: the registry preserves operator-controlled module flags, while the test database had those modules disabled. Enabled workflow fixtures now set those modules operational; focused disabled tests retain the legitimate 409 guard.
- Local Chrome visual acceptance is now evidenced: Home screenshots were captured at desktop/tablet/mobile widths, Contact and FAQ were inspected at responsive widths, mobile navigation and FAQ expansion worked, light/dark switching worked, and all public routes had equal document/client widths at 1440px, 768px and 390px. Production-domain verification remains separate.

## 2026-12-22 — Settled loans and closure records

- Settlements are now derived only from confirmed/posted repayment allocations and current loan/installment outstanding balances. No synthetic settled-loan rows are inserted.
- `LoanSettlement`, `SettlementRequest` and `SettlementDocument` plus migration `v8w9x0y1z2a3_settlement_records.py` back the admin and customer settlement surfaces.
- Normal/recovery repayments trigger idempotent settlement assessment; repayment reversal reopens the associated settlement record and audits the correction.
- Early-settlement requests deliberately expose the current balance basis and a `policy_status` of institutional policy not configured. Do not add a waiver, discount, fee or penalty without approved policy.
- Clearance letters remain disabled until an approved template/issuance policy exists. Settlement statements are generated from persisted snapshots.
- Evidence: `doc/LoanSettlement.md`; Alembic upgrade, 17 backend tests, Python compile and frontend production build passed locally. PostgreSQL and browser UAT remain unverified.

## 2026-12-11 — Loan management routes and activation

- Loan management is now represented by dedicated admin routes: `/admin/loans`, `/admin/loan-products`, `/admin/loan-products/create`, `/admin/loan-products/:productId`, `/admin/loan-products/:productId/edit`, `/admin/loan-applications`, `/admin/loan-applications/:applicationId` and `/admin/loan-approvals`.
- Product create/edit pages save complete configuration drafts through the existing API; product details expose configuration, linked applications and version history.
- The activation 404 was caused by the running backend process being older than the source code. The current live process exposes the activate route and returns an authentication response instead of a route 404 when unauthenticated.
- Product transitions are enforced server-side: draft -> published -> active -> inactive -> archived, with reactivation allowed only from inactive and archived products not silently reactivated.
## 2026-12-11 — Simplified product setup and individual application terms

- The active create-product route now uses a single-page form. It stores `term_days` and min/max day bounds while retaining `term_months` for compatibility with historical records and existing schedule services.
- Product default interest is kept separate from application `proposed_interest_rate` and `approved_interest_rate`. Proposal and approval are separate protected actions; the proposing officer cannot approve the adjustment.
- An approved application rate is passed to the backend quote service when the offer is generated. Existing product defaults and other applications remain unchanged.
- `/dashboard/loans` now exposes issued offers and acceptance, and `/admin/loan-disbursements` lists only applications with `offer_accepted` status for authorised manual disbursement recording.
- Outstanding: generated PDF offer files, full credit-assessment/offer-version/disbursement-evidence UI, PostgreSQL upgrade execution and manual browser acceptance remain to be completed/verified.

## 2026-12-13 — Offer letter generation

- Generated offer PDFs are rendered from structured Atbridge records with PyMuPDF, using the supplied Service Connect Limited wording as the authoritative template rather than mutating the sample PDF.
- Each offer version has one immutable document snapshot and SHA-256 digest in `loan_offer_documents`; files remain outside the public web root.
- The supplied Service Connect fees, default, set-off, CRMS, insurance, witness and validity clauses are rendered in the preview template. `OFFER_LETTER_LIVE_ENABLED=false` remains the safe development default until legal confirmation.
- Remaining production work is legal/compliance approval of Atbridge wording and configuration, plus a manual customer/admin browser acceptance check.

## 2026-12-22 - Registration and onboarding reference redesign

- The customer registration page uses a shared responsive shell for all seven stages: desktop progress sidebar, mobile compact layout, segmented progress, card-based forms and dark-mode tokens.
- Registration account creation remains backend-backed; Nigerian phone input is presented with a `+234` prefix and normalized before submission.
- Password fields are never included when an authenticated customer saves an onboarding draft.
- Evidence: frontend typecheck and production build passed; browser click-level UAT remains a manual acceptance step.
- The primary registration action is content-sized on desktop and remains full-width on mobile for easier touch interaction.
- The admin KYC badge now reads from `/api/v1/admin/kyc/summary`; it is independent of the dashboard-only metrics request and remains available on `/admin/kyc`.
- The KYC queue reports its authoritative summary to the parent admin shell, which refreshes it on focus, every 30 seconds, global branch changes and `atbridge:kyc-queue-refresh` events.
- The sidebar KYC count badge uses compact 10px typography to fit beside the menu label without affecting the count logic.
- The KYC queue endpoint uses bulk reads for reviews, checks, documents and assigned reviewers. Do not reintroduce `_kyc_customer_payload` into the list route because it is the detailed review payload and performs multiple per-customer queries.
- The KYC sidebar badge keeps the last confirmed value when a refresh fails or is aborted; an unavailable request must not be treated as a confirmed zero.
- When adding new backend routes, restart the local Uvicorn process if its OpenAPI document does not show them. The recovery summary path is explicitly registered before `/loan-recovery/{case_id}`.
- Loan Recovery is now derived from the existing loan schedule and confirmed repayment allocation fields. A recovery case is an operational follow-up record, not a second balance ledger. The recovery rate shown in the dashboard is explicitly a proxy: confirmed repayments this month on loans currently in the overdue queue divided by those repayments plus current overdue amount.
- Additive recovery persistence is in `recovery_cases`, `recovery_activities` and `recovery_promises`, introduced by `u7v8w9x0y1z2_recovery_operations.py`. No grace period, penalty, default, restructuring or waiver policy is assumed by this slice.

## 2026-12-22 - Compact loan approval queue

- The approval-only `ApplicationsTable` uses a compact fixed layout with smaller text, tighter tracking and reduced cell padding.
- Do not restore the approval queue's `min-w-[1250px]` requirement: it was the direct cause of the bottom horizontal scrollbar at normal desktop widths.
- Long applicant, reference and loan-product values are truncated inside their cells so the full queue remains within the available content width.
# 2027-01-01 Communication Management

- Communication delivery reuses the existing email outbox/adapters. Do not create a second email provider engine.
- Reminder classification reads `LoanInstallment` schedule and paid fields and must never mutate financial records.
- SMS/WhatsApp are intentionally not configured until approved providers and consent controls exist.
- Local development uses the email sandbox; all seeded communication rules are disabled by default.

## 2027-01-02 - Admin-assisted customer registration and identity capture

- Admin customer creation uses `ADMIN_ASSISTED` provenance and a short-lived activation link. Do not reintroduce temporary plaintext password delivery.
- Customer identity documents use camera capture sessions and `CUSTOMER_CAMERA`; supporting documents remain file-upload capable.
- Admin identity routes determine `ADMIN_CAMERA`/`ADMIN_FILE_UPLOAD` server-side and enforce permissions and branch scope.
- Migration `a3b4c5d6e7f8` is additive; run it on PostgreSQL before production use. Existing rows default to `LEGACY_UNKNOWN`.
