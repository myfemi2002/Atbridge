# Loan settlement and closure

## Scope

Settlements are permanent snapshots created from the existing loan and repayment records. The module does not seed or invent settled loans. A loan is eligible only when its authoritative principal and interest balances are zero, applicable instalment fees and penalties are zero, and no repayment remains pending verification.

## Persistence

- `loan_settlements` stores the immutable closure snapshot, settlement type, date, validation checks, statement status and reopen metadata.
- `settlement_requests` stores customer/staff early-settlement requests and the current quote basis.
- `settlement_documents` stores generated document references and snapshots.
- Migration: `v8w9x0y1z2a3_settlement_records.py`.

## Behaviour

Confirmed repayment posting calls the settlement assessor. It is idempotent and classifies recovery settlements when the loan has a recovery case; otherwise it records a normal settlement. Reversing a repayment reopens the loan and records the correction audit event. The admin reconciliation action assesses existing active/overdue loans with real zero balances so legacy fully-paid loans can be captured without changing their actual repayment date.

Early settlement requests currently remain policy-aware: the quote is a view of the current authoritative outstanding balances and is marked as having no institutional early-settlement policy configured. No waiver, discount, penalty or new charge is assumed. Review can approve or reject the request; final closure still requires verified allocations to reach zero.

## APIs

- `GET /api/v1/admin/settled-loans/summary`
- `GET /api/v1/admin/settled-loans`
- `GET /api/v1/admin/settled-loans/{id}`
- `GET /api/v1/admin/settled-loans/requests`
- `POST /api/v1/admin/settled-loans/requests`
- `POST /api/v1/admin/settled-loans/requests/{id}/review`
- `POST /api/v1/admin/settled-loans/reconcile`
- `GET /api/v1/admin/settled-loans/{id}/statement`
- `GET /api/v1/customer/settled-loans`
- `GET /api/v1/customer/settled-loans/{id}`
- `POST /api/v1/customer/settlement-requests`
- `GET /api/v1/customer/settled-loans/{id}/statement`

Clearance letters are intentionally unavailable until an approved clearance-letter template and issuance policy are configured. Settlement statements are generated from the stored snapshot and are available to the owning customer and authorized staff.

## Verification

Local checks completed on 2026-12-22: `python -m alembic upgrade head`, `python -m py_compile backend/app/main.py backend/app/models.py backend/app/schemas.py`, `python -m pytest -q` (17 passed), `npm.cmd run build -- --configLoader runner`, and `git diff --check`.
