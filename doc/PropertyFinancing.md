# Property financing integration

Property financing reuses the existing Atbridge loan engine. A property can
have one or more active `PropertyFinancingOption` records, each pointing to an
existing published loan product and recording property-specific deposit,
financing-limit, duration and document requirements.

Customer financing submission creates both a property application and a
standard `LoanApplication`. The existing credit-assessment service runs on the
loan application and the existing approval, offer-letter, acceptance and
disbursement routes remain authoritative. No second repayment or loan ledger
is created.

When an accepted loan is disbursed through the existing loan disbursement
endpoint, the verified disbursement is allocated to the linked property
purchase through `PropertyFundingAllocation`. Property purchase funding and
loan servicing remain separate: the allocation can complete the property
purchase balance while future loan repayments continue against the active
loan.

Endpoints:

- `GET/POST /api/v1/admin/properties/{property_id}/financing-options`
- `DELETE /api/v1/admin/property-financing-options/{option_id}` (soft disables)
- `POST /api/v1/customer/properties/{property_id}/financing-application`

Accounting mappings for property collections and financing settlements are not
invented by this module. The property report flags missing active Finance
mappings until approved mappings are configured.
