# Accounting and General Ledger

## Scope

Atbridge uses one shared double-entry engine for disbursements, verified repayments, interest adjustments and controlled manual journals. The system does not create a second accounting path for settlement or reconciliation.

## Controls implemented

- Ledger accounts support account type, parent account, normal balance, branch, active state and posting permission.
- Journal entries carry source, posting date, branch, status, approval and posting timestamps.
- System postings are balanced and idempotent by source type/source id.
- Manual journals begin as drafts, require at least two one-sided lines, cannot directly alter loan subledger balances, and require an open accounting period before posting.
- Account mappings are versioned and require active posting-enabled accounts.
- Accounting periods can be opened and closed; unposted journals prevent period closure.
- All accounting mutations require the relevant `accounting.*` permission and write an audit event.

## Admin endpoints

- `GET /api/v1/admin/accounting/summary`
- `GET|POST|PATCH /api/v1/admin/accounting/accounts`
- `GET|POST /api/v1/admin/accounting/mappings`
- `POST /api/v1/admin/accounting/mappings/{id}/activate`
- `GET|POST /api/v1/admin/accounting/periods`
- `POST /api/v1/admin/accounting/periods/{id}/close`
- `GET|POST /api/v1/admin/accounting/journals`
- `POST /api/v1/admin/accounting/journals/{id}/post`

The admin Accounting & General Ledger screen reads these endpoints directly. It does not display invented balances. Financial income reporting must classify actual ledger accounts; principal movements remain balance-sheet activity.

## Configuration dependency

The seeded ledger accounts are compatibility defaults from the existing financial engine. Production account codes, account ownership, event mappings, approval limits and reporting classifications still require finance approval. No unapproved mapping is activated automatically.
