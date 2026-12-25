# Property accounting readiness

Property purchase payments and financing allocations are persisted as property
subledger records. They are not automatically classified as revenue and this
module does not create a second general-ledger or repayment engine.

The existing Accounting Settings readiness endpoint now reports property
specific checks for:

- `property.payment` — customer payment collection mapping.
- `property.financing_disbursement` — financing settlement mapping.
- persisted verified customer payments and verified financing allocations that
  still require Finance-approved accounting treatment.

Until an authorised Finance Officer or Accountant configures and approves the
institution’s mappings, the property report remains `configuration_incomplete`
and the module must not be treated as ready for live GL posting. Pending,
rejected and reversed property payments are not included in verified funding.
Loan repayments remain in the existing loan ledger and are not property
purchase funding.

Required Finance review:

1. Confirm whether the institution owns the property, sells for a third party,
   or provides financing only.
2. Configure and validate the appropriate debit/credit mappings in the
   existing Accounting Settings workflow.
3. Confirm open accounting periods, branch treatment, reconciliation evidence,
   statement classifications and posting controls.
4. Reconcile synthetic and staging records before enabling any live posting.

No mapping is seeded or approved by the Property Management module.
