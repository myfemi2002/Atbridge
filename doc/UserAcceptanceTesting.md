# User Acceptance Testing Matrix

UAT is outstanding and must be run with synthetic accounts in an isolated environment.

| Persona | URL / flow | Expected result |
|---|---|---|
| Customer | `/register` through onboarding step 7 | Save/resume persists; validation and document requirements are clear; no OTP is introduced |
| Customer | loan products, application, offer, active loan, repayments, settled loans | Only own records appear; values agree with API; downloads require authentication |
| KYC officer | `/admin/kyc` | Search/filter persists through refresh; review decisions and document actions are permission-checked and audited |
| Loan officer/approver | product, application and approval routes | Status gates, maker/checker rules and offer acceptance gate work; duplicate clicks are idempotent |
| Accountant | `/admin/accounting/settings`, `/admin/gl`, `/admin/reports` | Readiness is not green while configuration is incomplete; GL report is read-only; trial balance totals balance |
| Collection staff | `/admin/collections/*` | Assignment scope, remittance self-verification prevention and receipt access work |
| Recovery officer | `/admin/loan-recovery` | Overdue/recovery actions use real records and authorised workflow |
| Auditor | audit and integrity routes | Exceptions are visible without automatic correction |

Test each applicable flow at 90%, 100% and 125% zoom on desktop/tablet/mobile widths. Capture role, synthetic record IDs, browser version and defect references. Do not use real customer data or live provider calls.
