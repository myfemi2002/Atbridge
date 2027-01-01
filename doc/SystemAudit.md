# Atbridge System Audit

## 2027-01-01 final dark-mode acceptance and regression stabilization

This addendum records the final acceptance pass for the Atbridge Midnight redesign. The approved navy/lime branding, light mode, logo assets, static corporate website content, theme persistence and financial status colours were preserved. No CMS, database reset, destructive migration, push or deployment was performed.

### Stabilization evidence

| Check | Result |
|---|---|
| `Push-Location backend; py -m pytest -vv --maxfail=1 --durations=25` | **40 passed, 1 PostgreSQL-only skipped, 1 warning in 151.61s** |
| Focused onboarding test | **1 passed in 15.06s**; it also passed in the full suite |
| `Push-Location backend; py -m alembic upgrade head` | Passed; current revision and head are `b4c5d6e7f8a9` |
| `Push-Location backend; py -m alembic check` | Reports pre-existing SQLAlchemy model/schema metadata drift; no migration was generated or applied |
| `Push-Location frontend; npm.cmd run lint` | Passed (`tsc --noEmit`) |
| `Push-Location frontend; npm.cmd run build` | Passed; existing large-chunk warning remains |
| Local browser acceptance evidence | Existing screenshots cover public, authentication, customer and admin surfaces at desktop/tablet/mobile widths; no horizontal overflow was observed |

### Onboarding timeout finding

The previously reported onboarding “timeout” was not an application deadlock. The affected test passes independently and in the complete suite. The earlier command stopped at the 120-second shell limit while the complete 41-item suite required 151.61 seconds. The slowest tests are multi-step financial integrations and repeated production-strength Argon2 password hashing. Hashing was not weakened and the test was not skipped or changed.

### Remaining verification blockers

- PostgreSQL fresh/upgrade/concurrency validation still requires an authenticated disposable PostgreSQL database.
- `alembic check` identifies model metadata drift that must be reconciled in a separately approved migration review; the database remains at the recorded migration head.
- Provider sandbox configuration, backup/restore evidence, production secrets/HTTPS and owner-led browser UAT remain outstanding.

Audit date: 2027-01-01 (stabilization addendum; historical findings below remain dated)
Scope: repository, FastAPI routes/models/migrations, React routes/API calls, tests, configuration and release controls.
Evidence is local only; no PostgreSQL, browser UAT, provider sandbox or production deployment was performed.

## Executive result

The core lending workflow, onboarding, KYC queue, collection staff foundations, settlement records, balanced journal posting, reconciliation queue and role-protected admin shell are implemented in the repository and covered by local automated tests to varying degrees. The system is **not production ready**.

The release is blocked by approved financial configuration/classifications, PostgreSQL validation, backup/restore evidence, provider configuration, production secrets/HTTPS, concurrency testing and user-led browser acceptance. The application deliberately continues to show configuration-required states rather than claiming those controls are complete.

## Evidence executed

| Check | Result |
|---|---|
| `Push-Location backend; python -m pytest -q` | 20 passed, 1 PostgreSQL-only test skipped, 1 dependency deprecation warning |
| `Push-Location backend; python -m alembic upgrade head` | Passed on the local SQLite smoke database, including `x0y1z2a3b4c5` |
| Backend `py_compile` for changed accounting/config modules | Passed |
| `Push-Location frontend; npm.cmd run lint` | Passed (`tsc --noEmit`) |
| `Push-Location frontend; npm.cmd run build -- --configLoader runner` | Passed; existing large-chunk warning |
| PostgreSQL fresh/upgrade/concurrency run | Not executed; credentials/environment unavailable |
| Browser role/zoom/accessibility UAT | Not executed in this audit |
| Provider sandbox calls | Not executed; integrations remain not configured |

## Module register

Status meanings follow the requested classifications. “Implemented but not verified” means repository/API evidence exists but browser, PostgreSQL or provider evidence is still absent.

| Module | Frontend / API evidence | Models / integration | Status | Priority / remaining dependency |
|---|---|---|---|---|
| Public website, legal and contact | `/`, public sections, `/contact`, contact API | Contact and reference data models | Implemented but not verified | P2 browser/accessibility and legal approval |
| Registration and seven-step onboarding | `/register`, `/customer/onboarding`; auth, draft, onboarding and document APIs | User, profile, draft, onboarding, document, kin/guarantor models | Implemented but not verified | P1 browser UAT, malware scanning, email delivery |
| Customer authentication and recovery | Customer login, staff login, reset endpoints | Argon2 hashes, revocable sessions, reset-token hashes | Implemented but not verified | P0 production HTTPS/secrets/rate-limit review; email provider required |
| Customer portal | Customer dashboard, loan centre, KYC, offers, active/settled loan pages | Ownership-scoped loan/KYC/settlement queries | Implemented but not verified | P1 full browser ownership and download UAT |
| KYC management | `/admin/kyc`, review/configuration/report routes | KYC requirements, reviews, history and document records | Implemented but not verified | P1 approved category/branch policy, scanning and provider configuration |
| Customer/staff administration | `/admin/customers`, `/admin/staff` | User, staff, roles, permissions, assignments | Partially implemented | P1 full role matrix, branch transfer/delegation and browser UAT |
| Loan products and applications | Dedicated product/application/approval routes | Versioned products, applications and status history | Implemented but not verified | P1 institution policy and browser lifecycle UAT |
| Credit assessment | Assessment/configuration routes and APIs | Versioned categories/templates/policies/snapshots | Implemented but not verified | P1 approved thresholds/templates; bureau integration remains external |
| Approval and offer acceptance | Approval queue, offer preview/acceptance and disbursement gates | Immutable offer/acceptance/document records | Implemented but not verified | P1 legal wording/signatory approval and browser UAT |
| Disbursement and active loans | Admin disbursement and loan/statement APIs | Loan, schedule, disbursement, journals | Implemented but not verified | P0/P1 PostgreSQL concurrency and bank/provider evidence |
| Repayments and reversals | Customer/admin recording, verification, reversal, receipt APIs | Repayment, allocation, unapplied credit, journals | Implemented but not verified | P1 proof/reconciliation and concurrency tests |
| Collection operations | `/admin/collections/*`, staff-linked agent profiles and remittances | Assignments, agent/employer remittances, receipts | Partially implemented | P1 remittance evidence/reconciliation, branch rules and UAT |
| Loan recovery | `/admin/loan-recovery` and recovery APIs | Recovery case/activity/promise models | Implemented but not verified | P1 overdue policy, restructuring/waiver rules and UAT |
| Settled loans | Admin/customer settled-loan and document routes | Settlement snapshot, quotation, policy and documents | Implemented but not verified | P1 approved settlement policy and formal ledger reconciliation |
| Accounting / GL | `/admin/gl`, `/admin/reports`, `/admin/accounting/settings` | Accounts, mappings, periods, journals, bank statements, matches | Partially implemented | P0/P1 approved mappings/classifications and PostgreSQL verification |
| Bank import/reconciliation | CSV/XLSX import, reconciliation queue and review API | Statement import/transaction/match records | Partially implemented | P1 configurable preview, one-to-many/partial allocation and UAT |
| Financial reports | Trial-balance endpoint and accounting UI | Derived from posted journal lines | Partially implemented | P1 approved opening balances and statement classifications; P&L/BS/cash-flow exports remain |
| Audit trail | Critical workflow audit events and protected viewer | Append-oriented audit event model | Implemented but not verified | P1 correlation IDs, immutable DB policy and export review |
| Savings/thrift and property financing | Existing pages/routes | Demonstration/reference content is explicitly labelled | Placeholder only / demonstration | P3 do not present as operational lending products |
| External KYC, payments, payroll, bureau, messaging | Adapter/configuration status only | No live provider success is claimed | External integration required | P0/P1 approved providers, sandbox evidence, webhook/replay controls |
| Deployment, backup and monitoring | Scripts and docs are development-oriented | No production infrastructure evidence | Configuration required | P0/P1 PostgreSQL, secret management, backups, restore drill and monitoring |

## Findings and corrective actions

### P0 — release blockers

1. Production configuration must use PostgreSQL, secure cookies over HTTPS and a non-empty field-encryption key. `backend/app/config.py` now rejects unsafe production combinations, but a real production configuration has not been supplied or tested.
2. No production backup/restore drill or disaster-recovery evidence exists. Do not launch without an encrypted backup, restore test and retention/ownership decision.
3. Financial policy approvals are missing for account mappings, reporting classifications, rate/rounding/allocation rules and settlement treatment. The setup page reports these as pending and the formal statements remain intentionally incomplete.

### P1 — launch-blocking operational gaps

1. Automatic system postings still use the compatibility ledger account resolver. The accounting mapping table is visible and readiness-tested but is not yet the authoritative resolver for every event. Finance must approve and connect event mappings before live posting.
2. PostgreSQL migration, isolation, locking and concurrent idempotency tests are unverified. SQLite is smoke-only.
3. External KYC, payment/bank, payroll, credit-bureau, email/SMS and document-malware services are not configured.
4. Browser UAT for customer, staff, finance and collection roles is outstanding.
5. Reconciliation now provides scored suggestions and explanations, but one-to-many, many-to-one, partial allocation and bulk allocation workflows are not complete. Manual confirmation remains required.

### P2 — important improvements

1. Add approved financial statement classifications, opening balance workflow and PDF/XLSX/CSV report exports.
2. Split the large frontend bundle with route-level loading after release risk is covered.
3. Complete branch financial mappings, bank account setup forms and configuration-version approval history.

### P3 — future scope

Savings/thrift and property-financing screens contain explicit demonstration/reference content and must remain visibly non-operational until separately approved and integrated.

## Safe next gate

Complete the finance-approved configuration, run the same Alembic history against a disposable PostgreSQL database, execute concurrency/security tests, perform encrypted backup/restore, configure providers in sandbox mode, then run the documented UAT matrix. Do not classify the system as ready before those gates have evidence.
