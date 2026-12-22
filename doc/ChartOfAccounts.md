# Chart of Accounts and Posting Matrix

The chart of accounts is institution-owned configuration. Atbridge stores the account tree and mapping versions but does not infer an institution's final numbering scheme.

Each account should have an approved code, name, account type (`asset`, `liability`, `equity`, `income` or `expense`), normal balance, branch scope where relevant, posting permission and an effective/audit history. Accounts used by historical journals are never deleted; they can be made inactive.

Before production use, finance should approve:

1. cash/bank, loan receivable, unapplied funds, fee, penalty, interest, refund and settlement accounts;
2. event-level debit/credit mappings and their effective dates;
3. branch and product overrides;
4. journal approval/posting/reversal roles;
5. trial-balance and financial-statement classifications.

Until those decisions are recorded, the application exposes the configuration workspace and preserves the existing engine mappings without fabricating a new accounting policy.
