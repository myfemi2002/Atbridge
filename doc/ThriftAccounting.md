# Thrift Accounting Boundary

Thrift contributions, schedules and payouts are persisted independently and are not silently posted into the loan sub-ledger. Verification and payout actions are audited. Payout creation checks rotational group collection before creating a payout and applies the package service charge.

The remaining accounting integration point is the institution-approved chart-of-accounts mapping for thrift cash, receivables, service income and payout liabilities. Until that mapping is approved, the operational records remain the source of truth and no synthetic journal is created.
