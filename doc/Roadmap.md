# Roadmap — Phased Delivery

Status: implementation in progress. Phase 0 repository/UI/dependency discovery is evidenced; Phase 1 foundation is partially implemented and locally smoke-tested. Dates and effort still follow client-approved scope, source rights and provider dependencies. See Task.md for IDs.

2026-12-10 checkpoint: React/Vite UI integrated; FastAPI/SQLAlchemy/Alembic foundation through migration head `3aea25ed4ba0`, password auth, sessions, CSRF, RBAC, audit events, persisted onboarding/document handling, public contact submissions, products, lending lifecycle, statements, settlement, reports, interest adjustments and theme persistence implemented. Frontend lint/build, backend tests, SQLite migration and refreshed live local smoke checks pass. PostgreSQL verification, effective-date/customer-notice controls, full finance/recovery/reporting UI, password-reset delivery, external providers, security review and browser UAT remain release gates.

| Phase | Scope | Exit gate |
|---|---|---|
| 0 Discovery | Confirm features, priority, licensing, provider and payroll decisions; inspect repository | Approved initial scope and rights; documented open decisions |
| 1 Foundation | Isolated repo/environments, FastAPI/PostgreSQL, React shell, design system, security and audit baseline | Fresh/upgrade migration, health/readiness, lint/build, auth/RBAC negative tests |
| 2 Public & onboarding | Website, calculator estimate, no-OTP authentication, customer/staff onboarding and dashboards | Responsive journeys, safe session/reset/CSRF tests, ownership checks, manual acceptance |
| 3 Core lending | Products/versioning, KYC cases, assessment, applications, approvals, offers, collateral/guarantors | Approved loan rules; validated estimates, maker-checker and accepted terms checks |
| 4 Financial operations | Ledger, disbursement, schedule, repayments, reconciliation, individual adjustment and settlement | Balanced postings, idempotency, concurrent failure tests, loan history preservation |
| 5 Operational modules | Agents, recovery, payroll/local governments, notifications and reporting | Approved operating model, scoped records, import validation, reports reconcile |
| 6 External services | Approved KYC, bureau, payments/bank, employment/payroll, messaging adapters | Actual sandbox evidence, provider authorisation, retry/reconciliation tests; required integrations ready |
| 7 Release & handover | Independent review, security/privacy/regulatory checks, backups, user acceptance, deployment and documentation | Written go/no-go, no critical blockers, approved production environment, client acceptance |
| 8 Later improvements | Additional providers, optional messaging, advanced analytics, other approved features | Separate prioritisation and acceptance |

Phases 3–6 can overlap where dependencies allow. Provider onboarding should start during discovery; implement contract interfaces early. Do not defer any integration or compliance function needed for lawful, safe initial operations. If manual methods are permitted and approved, they may support a smaller initial release; do not assume this automatically.

## Priority framework
- Critical: launch essentials, including identity/employment checks as required, lending lifecycle, repayments, accounting, audit, authentication, security, applicable bureau reporting and chosen payment model.
- High: individual interest adjustment, agents, expanded payroll/reconciliation, operational reports; promote to critical if client relies on these at launch.
- Medium: more providers, richer dashboards, bulk enhancements where not operationally essential.
- Low: optional channels and advanced analytics; no mobile-native app or OTP in initial scope.

### 2026-12-20 - Unified staff and collection operations

The current objective for operational collections is now implemented on the existing administration portal: staff-linked collection profiles, granular collection permissions, assignment-scoped customer/loan views, collection recording through the existing repayment engine, receipt access, remittance controls and responsive collection navigation. The next priorities are bank statement import, automatic matching/reconciliation, recovery, settled loans, customer repayment verification, accounting clearing configuration and PostgreSQL/financial-integrity testing. A separate mobile Collection Agent Portal is not part of the roadmap.

## Release criteria (all applicable)
1. Written rights/scope, approved loan/interest and repayment policies; client-controlled isolated environments.
2. Verified required KYC, employment and credit processes, authorised providers/payroll arrangements, no fake integration outcomes.
3. Mandatory PostgreSQL, financial, RBAC/ownership, security, migration, frontend and regression tests pass; documented manual acceptance.
4. Ledger/reconciliation and sample statements agree; no duplicate disbursements or unauthorised adjustments.
5. Independent security and applicable legal/compliance review, password reset delivery, appropriate authentication strength and incident/backup/restore readiness. If mandatory MFA conflicts with no-OTP scope, escalate before launch rather than bypassing the control.
6. Production approval, handover materials, secure credential transfer, agreed support/warranty and known limitations.

## Proposed responsibilities
Client: prioritise features; decide business rules; obtain provider accounts/authorisations, payroll arrangements and branding; fund subscriptions; approve UAT and launch. Developer: implementation, tests, deployment documentation, technical handover. Finance/compliance: approve financial rules and applicable obligations; independent reviewer: security/code assessment. Dates and named owners to be agreed; no deadline promised.
# Implementation update — 2026-12-11

The current Phase 3 lending slice now has dedicated admin routes for products, applications and approvals, with draft persistence, product version history and backend lifecycle validation. Full credit assessment, collections, disbursement operations and PostgreSQL/browser acceptance remain later or unverified work.
## 2026-12-11 delivery note

The product-creation simplification, day-based terms, individual application-rate approval and accepted-offer disbursement queue are implemented on the existing lending foundation. Generated offer PDFs, full credit assessment and PostgreSQL upgrade/browser acceptance remain follow-up work.
## 2026-12-13 delivery note

The customer Loan Centre navigation slice is implemented on the existing lending foundation. Dedicated customer product, application, offer, active-loan and repayment pages are now available; draft resume enhancements, PDF offer download, repayment transaction history and manual browser acceptance remain follow-up items where the current backend does not yet expose the required operation.
Offer-letter release gate: configure and approve Atbridge company identity, signatory, validity, fee/default/security/insurance/data-sharing clauses; render and review a real customer PDF in UAT; verify private storage, digest integrity, acceptance and disbursement gating on PostgreSQL before enabling `OFFER_LETTER_LIVE_ENABLED`.
