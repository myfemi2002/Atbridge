# Financial Reconciliation

The reconciliation page is `/admin/repayments/reconciliation`.

Reconciliation records compare confirmed repayment postings with funds received through a channel such as cash, bank transfer or POS. A reconciliation record stores the reporting period, expected amount, received amount, matched amount, unmatched amount and review status.

The module deliberately does not write off discrepancies or create a second repayment. Any financial adjustment must continue through the authorised repayment, reversal or accounting workflow.

The collection report at `/admin/repayments/reports` uses confirmed and posted repayments only; pending verification is excluded.
