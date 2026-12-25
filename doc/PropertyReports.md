# Property reports

`GET /api/v1/admin/properties/reports` returns persisted property inventory,
application, purchase, payment and operations metrics, including the last
twelve months of verified property collections. Outstanding purchase balances
subtract verified customer payments and verified financing allocations; loan
repayments are never counted as property payments.

The report also exposes an accounting-readiness warning for the approved
property payment and property financing settlement event mappings. Missing
mappings are reported rather than silently posting property records to the
general ledger.
