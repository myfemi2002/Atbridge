# Bank Import and Financial Reconciliation

## Import

Authorized staff can import CSV or simple XLSX statements for an active configured bank account. Rows are fingerprinted and duplicate rows are retained as duplicate exceptions. The importer validates and stores statement transactions only; it never creates a repayment, posts a journal or changes a loan balance.

## Matching

The reconciliation queue suggests existing confirmed/posted repayments using amount and reference evidence. Exact or single-candidate suggestions are still reviewer decisions. A reviewer can match a transaction to an existing repayment or mark it as an exception. Matching creates a reconciliation record and does not post a second repayment.

## Required production controls

- approve bank-account ownership and ledger-account mapping;
- define statement-column mappings per bank format;
- require reviewer separation for high-risk exceptions;
- resolve unmatched, ambiguous, duplicate and over/under-payment exceptions;
- retain import files and audit events under the institution retention policy.

Endpoints: `GET|POST /api/v1/admin/accounting/bank-accounts`, `POST /api/v1/admin/accounting/bank-statements/import`, `GET /api/v1/admin/accounting/reconciliation` and `POST /api/v1/admin/accounting/reconciliation/{id}/review`.
