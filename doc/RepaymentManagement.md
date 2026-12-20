# Repayment Management

The repayment workflow is available at `/admin/repayments`.

## Bulk repayments

1. Open `/admin/repayments/bulk`.
2. Download the CSV template or upload a UTF-8 CSV/XLSX file.
3. Validate the file. Loan reference and payment amount are authoritative; customer names are identification only.
4. Save the validated batch. Invalid rows remain visible in the batch error report.
5. An authorised user can create pending repayment records from valid rows.
6. Verify the resulting pending repayments from the repayment dashboard before financial allocation.

Repeated processing is protected by the import row and transaction reference checks. Uploading a file does not itself confirm that funds were received.

## Related pages

- `/admin/repayments/agents` — collection agent accounts and active-loan assignments.
- `/admin/repayments/agent-remittances` — funds remitted by collection agents.
- `/admin/repayments/employer-remittances` — employer remittance receipts and unallocated balances.
- `/admin/repayments/reconciliation` — review recorded collections against received funds.
- `/admin/repayments/reports` — confirmed collection totals by payment channel.
- `/admin/repayments/settings` — verification and import safeguards.

Confirmed repayments continue to use the existing allocation and ledger posting service. Reversals continue to use the existing reversal workflow.
