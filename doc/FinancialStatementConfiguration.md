# Financial Statement Configuration

`GET /api/v1/admin/accounting/trial-balance` derives debit and credit movements from posted journal lines and supports date and branch filters. It explicitly reports that opening balances are unavailable. It is not a final institutional statement.

Formal profit and loss, balance sheet and cash-flow statements are not presented as complete because approved classifications, opening balances, branch mappings and reporting currency are not stored. Principal repayments must not be classified as income.

## Release requirements

1. Approve and persist account classifications and reporting currency.
2. Define and authorize opening balances and comparison periods.
3. Add controlled drill-down and approved PDF/XLSX/CSV exports.
4. Reconcile statement totals to the GL integrity report and subledgers.
5. Obtain finance sign-off before displaying a report as final.
