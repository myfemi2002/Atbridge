# Accounting Configuration and Readiness

The accounting setup screen is available at `/admin/accounting/settings` for authorised finance users. It exposes a live readiness checklist and a read-only General Ledger integrity report.

## Readiness checks

The API endpoint `/api/v1/admin/accounting/readiness` checks required compatibility accounts and their active/posting-enabled state, active event mappings, active bank accounts and ledger links, open accounting periods, reporting currency, financial-statement classifications and branch financial mappings.

Any non-validated check keeps `ready=false`. The endpoint does not manufacture account codes, policy approvals or classifications.

Finance must approve the institution’s chart of accounts, event mapping matrix, currency, branch policy, period calendar, cash/receivable/income/fee/penalty/clearing/refund/expense/equity classifications and settlement policy.

Current limitation: system posting call sites still resolve the compatibility account set in `backend/app/finance.py`; the `AccountingMapping` table is available but is not yet the authoritative resolver for every event. This remains a launch dependency.
