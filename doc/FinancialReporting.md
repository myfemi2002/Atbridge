# Financial Reporting

The reporting surface currently provides a live ledger overview, account balances, total debits/credits, journal status and reconciliation exception counts. These values are derived from stored journal lines and bank transactions.

The application deliberately does not label a balance as a production trial balance, income statement, statement of financial position or cash-flow statement until finance approves the chart-of-accounts classifications and reporting rules. When approved, reports must be generated from posted journals only, apply the configured period and branch scope, exclude principal from income, and show the source period and ledger basis.

The admin `Reports & Audit` section now uses the same accounting workspace rather than a placeholder. Export and formal statement layouts remain a controlled follow-up after the accounting mappings and presentation policy are approved.
