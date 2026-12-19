# Offer-letter policy confirmation required

The supplied Service Connect Limited offer text is now the authoritative document template for this environment. Customer and loan values are filled from the approved database snapshot; the legal wording is rendered from the supplied template.

- management fees and fee caps;
- penalty/default rates and events of default;
- collateral, guarantor and stock/security requirements;
- insurance requirements;
- right of set-off;
- credit bureau/CRMS and data-sharing notices;
- legal expense recovery;
- representations, warranties and change-in-circumstances duties;
- offer and condition-precedent validity periods;
- Atbridge legal entity, address, contact details, signatory and witness requirements.

Development defaults set `OFFER_LETTER_LIVE_ENABLED=false`. Documents generated with that setting are clearly marked `PREVIEW ONLY — POLICY CONFIGURATION REQUIRED`. This prevents the supplied Service Connect terms from becoming an unintended Atbridge contract. Before production activation, the responsible legal/compliance owner must configure the approved clauses, company identity and validity in the environment or an approved settings store, review the rendered PDF, and set the live flag through the deployment process.

Development-only smoke acceptance remains available to preserve the existing synthetic lifecycle test, but it is not exposed by the customer interface and is not an acceptable production execution method. Customer typed/drawn acceptance is recorded as preview acceptance while live issuance is disabled, and preview acceptance cannot unlock disbursement.
