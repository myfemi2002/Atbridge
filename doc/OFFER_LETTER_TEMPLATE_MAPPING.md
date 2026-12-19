# Atbridge offer-letter template mapping

## Source reference

The supplied four-page PDF, `APPROVED OFFER LETTER SERVICE CONNECT LIMITED----SAMPLE.pdf`, was reviewed as a visual and content reference. It contains borrower identity, offer terms, conditions, default/remedy language, validity, acceptance and witness sections.

The implementation does not overlay data on that PDF and does not copy Service Connect Limited's legal terms. It renders a new A4 PDF from Atbridge data so that an offer remains readable when terms, customer details or product settings change.

| Reference section | Atbridge source | Behaviour |
| --- | --- | --- |
| Borrower name, address, phone and email | `users`, `customer_profiles` | Snapshot at generation time |
| Customer reference | `customer_profiles.customer_reference` | Snapshot; shown as not provided when absent |
| Product, purpose and application reference | `loan_products`, `loan_applications` | Snapshot of the approved application |
| Principal, interest, total repayment and installment | `loan_offers` | Uses the authoritative backend quote |
| Rate period, frequency and interest method | `loan_product_configurations`, `loan_products` | Reads persisted product configuration |
| Fees, penalties, security | product configuration JSON | Rendered only when configured; never inferred from the sample |
| Issue date, expiry and offer version | `loan_offers` plus `.env` validity setting | Versioned immutable snapshot |
| Acceptance | authenticated customer offer acceptance | Recorded against the offer version in the existing offer workflow |
| Company identity and signatory | offer-letter settings in `.env` | Empty values are explicitly shown as not configured |

Generated files are stored under the configured private document directory. The database stores the relative storage name, template version, SHA-256 digest and complete JSON snapshot. The customer and admin endpoints stream the authenticated document; no public file URL is exposed.

