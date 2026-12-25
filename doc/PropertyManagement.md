# Property Management Completion

The property module uses the existing Atbridge authentication, module registry,
permissions and lending boundary. Instalment purchases are not loans: a
customer payment remains `pending` until an authorised property payment officer
verifies it. Only `verified` payments reduce `outstanding` and update purchase
progress.

## Lifecycle

`draft -> verified -> published -> reserved -> payment_in_progress -> fully_paid -> completed`

`sold_out` is applied only when an authorised sale-finalisation action succeeds.
Finalisation requires a fully paid purchase, an issued purchase document and
completed handover. Fully paid alone does not make a property sold.

## API surface

- Admin properties: `/api/v1/admin/properties`, dashboard, verify, publish and media endpoints.
- Customer catalogue: `/api/v1/customer/properties`.
- Applications: customer application and admin approve/reject endpoints.
- Purchases: `/api/v1/customer/property-purchases` and `/api/v1/admin/property-purchases`.
- Payments: submit/record, verify, reject, reverse and customer receipt/statement endpoints.
- Documents and handover: admin issue, complete handover and finalise sale endpoints.

Private property media is stored below the configured document storage root and
served only through an authenticated media endpoint. Media records retain
category, cover-image, caption, alternative text, enabled state and ordering
metadata. See `PropertyMediaManagement.md` for the gallery and rotation
workflow.

Payment mutation endpoints require the existing CSRF session guard and
property-specific permissions. Duplicate idempotency keys and transaction
references are rejected. Property financing options and applications link to
the existing loan product, credit assessment, offer, disbursement and
repayment workflows. Verified loan-disbursement allocations reduce the
property purchase funding balance without changing the independent loan
repayment balance. No duplicate loan ledger is created.

Active reservations are additionally protected by the PostgreSQL/SQLite partial
unique index `uq_property_purchases_active_property`; the approval route also
locks the property row and returns a controlled conflict on a concurrent race.
PostgreSQL concurrency, browser acceptance, backup restoration and Finance
approval remain release validation tasks. See `PropertyAccounting.md` and
`PropertyManagementUAT.md`.
