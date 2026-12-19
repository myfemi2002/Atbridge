# Lending Platform – Proposed Functional Requirements

**Document status:** Draft for client review and approval  
**Initial target customers:** Local government employees  
**Purpose:** Define the proposed modules, lending workflow and requirements for a phased implementation.

## 1. Overview

The proposed application will manage the lending process from customer registration to final loan settlement or recovery. It should support customer self-service and authorised staff operations, configurable loan products, flexible repayment arrangements, financial reporting and secure administration.

The existing platform can serve as a reference, subject to agreed ownership and licensing terms. A dedicated application will be required if the client requires full source code handover on terms not available for the existing platform.

The existing platform is currently not connected to any external APIs, as confirmed by the developer. Its reported core lending capabilities must be verified against the client's requirements before they are accepted for production use.

## 2. Proposed Functional Modules

### 2.1 Customer Registration and Onboarding

- Allow customers to register and create an account, or authorised staff to register customers on their behalf, subject to the agreed onboarding model.
- Capture personal information, contact details and residential address.
- Capture employment information, staff ID, department, local government, salary and payroll details where applicable.
- Capture bank account information and next-of-kin or guarantor details where required.
- Allow secure upload of supporting documents, including identification, staff ID and payslips where required.
- Allow customers to track onboarding and verification status.
- Prevent duplicate customer records and support controlled correction of profile information.
- Provide authorised staff with a database-backed customer directory, tabbed customer details, protected profile editing, status actions and reversible archival that preserves financial and audit history.
- Present applicable privacy notices and capture necessary authorisations.

### 2.2 Customer Verification (KYC)

- Support BVN, NIN, identity and bank account verification, according to applicable requirements.
- Support facial verification and liveness checks where required.
- Support employee and salary verification through authorised providers, payroll records or approved manual verification.
- Maintain verification statuses: pending, verified, failed and under review.
- Allow authorised compliance officers to review exceptions and request additional documentation.
- Maintain verification references, timestamps and history without exposing sensitive identity details unnecessarily.
- Integrate approved third-party verification APIs when provider access becomes available.

### 2.3 Loan Packages

- Allow administrators to create, edit, activate and deactivate loan products.
- Configure minimum and maximum loan amounts, default interest rates, interest calculation methods and repayment durations.
- Configure processing fees, applicable penalties, repayment frequency and eligibility requirements.
- Define collateral, guarantor and approval requirements for each product.
- Support daily, weekly and monthly repayment schedules as applicable.
- Preserve existing loan terms when default product settings change; version product configurations where necessary.
- Store product lifecycle configuration, fees, eligibility/security policy settings and immutable version snapshots in the database; only active published products are available for new public/customer applications.

### 2.4 Loan Applications

- Allow customers or authorised staff to submit loan applications.
- Select an available loan package, requested amount and duration.
- Display estimated repayment terms, fees and total repayment before submission.
- Upload required documents and monitor application status.
- Allow authorised staff to request additional information, return an application for correction or withdraw it according to policy.
- Maintain a complete application history.
- Persist drafts for save/resume, record controlled correction/resubmission transitions, and create in-app notifications without claiming external delivery.

### 2.5 Credit Assessment

- Assess customer income, salary, financial commitments and repayment capacity.
- Conduct credit bureau enquiries through approved third-party providers, subject to applicable authorisation.
- Record assessment findings, eligibility decisions and recommended loan amounts.
- Apply configurable affordability and eligibility rules.
- Allow authorised staff to review credit assessment exceptions with documented reasons.

### 2.6 Loan Approvals

- Allow authorised officers to approve, reject or return loan applications for review.
- Configure approval levels based on loan amount, risk and staff authority.
- Support permission-based review and approval. Where a configured control requires maker-checker separation, enforce it; the agreed pre-disbursement application workflow allows the same authorized officer to review, adjust and approve.
- Record approval decisions, reasons, comments, dates and officers involved.
- Prevent unauthorised disbursement or approval bypass.

### 2.7 Offer Letters and Agreements

- Generate loan offer letters using configurable templates.
- Include approved loan amount, interest, fees, repayment schedule, total repayment and applicable terms.
- Obtain and record customer acceptance before disbursement.
- Preserve accepted offer letters and agreement versions.
- Generate revised offers where approved loan terms change before disbursement.

### 2.8 Collateral and Guarantor Management

- Record collateral and guarantor information where required by the loan product.
- Capture collateral description, estimated value, verification status and supporting documents.
- Track guarantor verification and acceptance where applicable.
- Manage collateral status, release and recovery activities according to agreed procedures.

### 2.9 Loan Disbursement

- Release funds only after required approvals, customer acceptance and pre-disbursement checks are completed.
- Support authorised manual disbursement or automated bank transfers through approved providers.
- Generate unique transaction references and record payment evidence.
- Track disbursement status and reconcile payment outcomes.
- Prevent duplicate disbursement.
- Activate the loan and repayment schedule after confirmed disbursement.

### 2.10 Repayment and Collection Management

- Support daily, weekly and monthly repayments according to loan terms.
- Support manual bank transfers, cash collections, authorised direct debit or payroll deductions as agreed.
- Record full and partial repayments, payment method, collection date and transaction reference.
- Allocate repayments according to the agreed loan policy and update balances automatically.
- Generate receipts and customer loan statements.
- Identify missed and overdue repayments.
- Support authorised reversals and corrections without deleting original transaction records.
- Reconcile received payments against bank statements, provider settlements or payroll remittances.

### 2.11 Agent Management

- Register collection agents and assign customers, branches or collection areas where applicable.
- Monitor daily collections and agent performance.
- Record remittances and reconcile agent collections against received funds.
- Identify outstanding remittances and collection discrepancies.
- Restrict agent access to assigned responsibilities and authorised customer records.

### 2.12 Loan Recovery and Settlement

- Identify overdue and defaulted loans using configurable rules.
- Track recovery actions, repayment arrangements and follow-up dates.
- Send appropriate repayment reminders and overdue notices.
- Support authorised restructuring, waivers and settlements.
- Generate settlement statements and close fully repaid loans.
- Manage collateral release where applicable and retain the loan history.

### 2.13 Credit Bureau Reporting

- Prepare loan and repayment information for submission to authorised credit bureaus.
- Report disbursements, outstanding balances, arrears, defaults, restructuring and settlements as required.
- Support approved API or file-based submission methods.
- Track pending, submitted, accepted, rejected and corrected records.
- Retry eligible failed submissions and provide reconciliation and correction workflows.
- Apply the reporting schedule and data format agreed with the provider and applicable regulatory requirements.

### 2.14 Accounting and Financial Reports

- Maintain accurate accounting records for all financial transactions using a balanced double-entry ledger.
- Provide loan disbursement, repayment, collection, outstanding balance and overdue reports.
- Provide income and expenditure, trial balance, profit and loss, balance sheet and cash flow reports where supported by the accounting configuration.
- Support bank, agent and payroll reconciliation.
- Support date, loan product, branch or other relevant filters.
- Provide authorised exports in PDF, Excel and CSV formats where applicable.
- Ensure reports reconcile to the accounting ledger and preserve historical financial records.

### 2.15 Local Government and Payroll Management

- Register participating local governments and their departments.
- Manage employee and payroll records with appropriate access restrictions.
- Support authorised manual entry or bulk Excel/CSV upload with validation and duplicate checks.
- Record salary, payroll number and employment verification status as required.
- Calculate salary-based loan eligibility using approved business rules.
- Manage authorised salary deductions and payroll remittances where a formal arrangement exists.
- Reconcile expected deductions against amounts received and identify discrepancies.
- Support payroll API integration if an authorised and suitable interface is available.

### 2.16 Notifications and Communication

- Provide in-app notifications and configurable email/SMS notifications through approved providers.
- Notify customers of application submissions, verification outcomes, approval decisions, disbursements and repayments.
- Send repayment reminders and overdue notices according to the agreed communication policy.
- Maintain notification templates and delivery history.
- Support WhatsApp integration as an optional enhancement, subject to provider access and applicable permissions.

### 2.17 Audit Trail and Security

- Record critical customer, staff, administrator and system activities automatically on the backend.
- Capture the actor, action, record reference, timestamp, outcome and relevant changes.
- Record approvals, disbursements, repayments, interest adjustments, reversals, configuration changes and permission changes.
- Prevent ordinary application users and administrators from editing or deleting audit records.
- Apply role-based access control, least privilege and maker-checker controls for critical actions.
- Protect personal and financial information through secure authentication, encryption, access controls and appropriate retention policies.
- Never store passwords, PINs, API secrets or unnecessary full identity numbers in audit logs.
- Support authorised audit reviews and exports.

### 2.18 System Administration and Settings

- Manage staff, departments, roles and permissions.
- Configure company branding, loan policies, approval limits and operational settings.
- Manage branch or organisational access where applicable.
- Configure external service providers and integration settings securely.
- Manage notification templates and report permissions.
- Support backup, recovery and operational monitoring arrangements.
- Maintain an audit history of configuration changes.

### 2.19 Individual Loan Interest Adjustment

#### Purpose

Allow authorised personnel to propose a special interest rate, interest discount or waiver for an individual customer's loan without changing the default loan package or affecting other customers.

#### Functional requirements

- Search for a customer by name, customer reference or other authorised search field and select the specific loan or application.
- Display the loan principal, default product rate, current contractual rate, interest calculation method, accrued interest, repayments already made, outstanding balance and repayment schedule, as applicable.
- Allow authorised staff to propose an individual rate increase, reduction, discount or waiver within configured business limits and applicable loan terms.
- Support a zero-interest arrangement where approved and permitted.
- Require an adjustment type, reason, proposed effective date and supporting documentation where required.
- Display a before-and-after calculation preview, including the adjusted interest, remaining repayment amounts, due dates and outstanding balance.
- Require approval by an authorised officer other than the officer who initiated the adjustment (maker-checker).
- Apply the approved adjustment only to the selected loan and only from the authorised effective date.
- Preserve the original contractual terms, prior rates, previous schedules and all recorded repayments.
- Generate a revised offer or agreement and obtain customer acceptance where required before the adjustment takes effect.
- Create appropriate accounting entries for approved financial adjustments; never silently overwrite posted transactions or historical balances.
- Notify the customer of the approved change and make the revised loan terms or statement available where applicable.
- Record the request, decision, effective date, previous and new values, officer identities and reason in the audit trail.
- Prevent duplicate application of the same approved adjustment and reject stale requests if the loan has materially changed since the preview.

#### Adjustment rules by loan status

| Loan status | Adjustment rule |
| --- | --- |
| Draft or pending application | Authorised staff may propose a special rate, subject to approval. |
| Approved but not disbursed | Requires approval and a revised offer letter and customer acceptance where applicable. |
| Active | Requires approval, compliance with contractual terms, any required customer acceptance and recalculation of the remaining obligations. |
| Overdue | Allow approved reductions, waivers or restructuring under the applicable recovery policy. |
| Fully settled | No direct rate change; use a separately authorised financial correction process where justified. |
| Rejected or cancelled | Do not apply an adjustment to an inactive application. |

#### Example: adjustment before disbursement

Assume a flat interest rate for the entire loan term, excluding fees and penalties. This example is not an annualised interest rate or a reducing-balance calculation.

| Description | Original | Adjusted |
| --- | ---: | ---: |
| Loan principal | NGN 500,000 | NGN 500,000 |
| Flat interest rate | 20% | 15% |
| Total interest | NGN 100,000 | NGN 75,000 |
| Total repayment | NGN 600,000 | NGN 575,000 |
| Customer interest savings | — | NGN 25,000 |

For an active loan, the calculation must follow the actual contractual interest method, effective date, accrued interest, prior repayments and applicable business rules. The application must not simply recalculate the original principal and overwrite the existing loan history.

#### Proposed admin workflow

1. Open Loan Management > Individual Interest Adjustment.
2. Search for the customer and select the loan.
3. Review the existing loan terms and outstanding obligations.
4. Enter the proposed adjustment, effective date and reason.
5. Preview the revised repayment terms.
6. Submit the request for approval.
7. An independent authorised officer approves or rejects the request.
8. Obtain revised customer acceptance where required.
9. Apply the approved change, update the remaining repayment schedule, post applicable accounting entries and notify the customer.
10. Retain the full adjustment history for review and audit.

#### Acceptance criteria

- Adjusting one customer's loan does not change the loan package rate or any other customer's loan.
- Unauthorised staff cannot propose or approve adjustments.
- An initiating officer cannot approve their own request.
- Rejected or pending requests do not change contractual loan terms, balances or schedules.
- Required customer acceptance and effective-date conditions are satisfied before application.
- Approved calculations use the configured interest method and reconcile with accounting records.
- Previous repayments and original loan terms remain available.
- Duplicate or concurrent submissions do not apply an adjustment twice.
- All critical actions are recorded in the audit trail.

## 3. Proposed End-to-End Lending Workflow

1. Customer registration and onboarding.
2. KYC, employment and salary verification, as applicable.
3. Selection of a loan package and submission of a loan application.
4. Credit assessment and eligibility review.
5. Individual interest adjustment, where requested and approved.
6. Loan approval or rejection.
7. Offer letter generation and customer acceptance.
8. Collateral, guarantor or repayment mandate verification, where required.
9. Loan disbursement and activation of repayment schedule.
10. Repayment collection, recording and reconciliation.
11. Loan settlement or recovery.

Accounting, credit bureau reporting, security, audit trail and notifications operate throughout the applicable stages. Adjustments to active loans must follow the separate approval and amendment workflow described in Section 2.19.

## 4. External Integration Requirements

The current platform does not connect to external APIs. The following integrations are proposed, subject to the client's business model, provider availability, approval and commercial arrangements.

| Integration | Purpose | Dependency |
| --- | --- | --- |
| KYC API | Identity and bank account verification | Authorised provider account and credentials |
| Credit bureau | Credit enquiries and loan performance reporting | Bureau agreement and approved submission method |
| Payment and banking | Loan disbursement, payment confirmation and repayment collection | Approved payment or banking provider |
| Employment and payroll | Verify employment, salary and authorised deductions | Local government agreement, approved payroll API or controlled file/manual process |
| Email and SMS | Transaction notifications and repayment reminders | Messaging service account and credentials |
| Direct debit | Automated repayment collection, if selected | Supported provider and valid customer mandates |

Audit trail, core accounting and internal reports can be developed within the application without a mandatory third-party API subscription. Third-party service fees and institutional approvals are separate from application development costs.

## 5. Preliminary Priorities and Client Confirmation

The priorities below are suggestions for discussion, not an approved implementation schedule. Any functionality required for safe operations or applicable compliance must be completed before launch.

| Priority | Proposed scope |
| --- | --- |
| Critical – before launch | Customer onboarding, required identity and employment verification, loan products, applications, credit assessment, approvals, agreements, disbursement, repayment, essential accounting, access controls, audit trail, applicable compliance reporting and the selected repayment mechanism. |
| High – before launch if operationally required; otherwise shortly after | Agent management, expanded payroll management, individual interest adjustment, additional reconciliation tools and operational reports. |
| Medium – later phases | Additional provider integrations, enhanced dashboards, expanded bulk processing and advanced reporting. |
| Low – future enhancements | Optional messaging channels, advanced analytics and other non-essential improvements. |

The client should confirm:

- All expected features and their priority levels.
- Whether registration is self-service, staff-assisted, bulk employee onboarding or a combination.
- Preferred loan products, interest calculation methods, fees, repayment frequencies and approval rules.
- Whether repayments will be collected manually, through direct debit or through payroll deductions.
- Local government and payroll verification arrangements.
- Preferred KYC, credit bureau, payment and messaging providers.
- Individual interest adjustment limits, eligible loan statuses and approval authority.
- Source code ownership, licensing, deployment and support requirements.

The final development scope, responsibilities, costs and delivery dates should be agreed after these requirements are confirmed and the existing platform has been assessed.

## 6. Security, Data Protection and Handover

- Keep the dedicated application database and hosting environment separate from other clients' environments and data.
- Use client-controlled infrastructure and securely managed, role-specific credentials as agreed.
- Conduct appropriate technical, security and data protection reviews before production launch, including review against the Nigeria Data Protection Act 2023 and other applicable requirements.
- Confirm the client's regulatory obligations and approved provider arrangements; this document is not a regulatory compliance certification.
- Agree on source code rights, repository access, deployment documentation, knowledge transfer and handover deliverables in writing.
- A 30-day post-handover defect warranty may be agreed for the approved development scope. New features, ongoing maintenance and additional integrations should be covered by a separate agreement.

---

**Review status:** Proposed requirements only. Existing capabilities, client priorities, external providers, legal obligations and implementation dates have not been independently verified or finalised.

## 7. Product Experience and Authentication (additional project baseline)

### Product goals and users
- Deliver a dedicated lending application with a public website, customer onboarding, customer portal and staff workspaces; initial target local government employees. Temporary brand FinServe, replaceable; NGN and Nigerian locale.
- Proposed roles: customer, super admin, administrator, loan officer, credit/compliance officer, approving officer, accountant, agent, recovery officer and management. Super Admin is a protected trusted role with automatic access to implemented administrative functions; ordinary roles and privileges remain permission-based and configurable.
- Customers can see their own applications, offers, loans, repayment schedules, statements, verification status and notifications. Staff access depends on assigned authority and record scope.

### Public website and onboarding
- Responsive homepage, products, individual product details, calculator, how-it-works, about, FAQs, contact, privacy and terms. Estimates labelled; no fabricated regulatory endorsement or guaranteed loan approval.
- Multi-step account creation, personal information, employment, salary/bank, identity documents, conditional next-of-kin/guarantor, review and submit. Support save/resume, validation, profile completion, staff-assisted registration where approved and document status.
- No OTP at registration, after registration or login. Separate password-based customer/staff access; password recovery via secure expiring single-use link. No OTP screens or flows. KYC is a distinct business verification process. If launch requires stronger authentication, resolve with client/security before production.
- Customer portal: overview, profile, verification, products/apply, applications, active loans, offers/agreements, repayments, transactions, documents, notifications, support and settings.
- Staff workspace: configurable role-based menus, overview KPIs, operational work queues, filters, search, responsive tables and secure exports. See design.md for screen inventory and visual design.

### Non-functional requirements
- Server-enforced access, protected PII, secure sessions, CSRF, private documents, audited decisions, rate limits and reliable error handling. Use synthetic data in development. Preserve original loan history and accurate accounting.
- Configurable approved workflows with explicit states; external integrations unavailable until configured and verified. Provider errors and pending outcomes must be visible, never silently successful.
- Responsive and keyboard-accessible desktop/tablet/mobile UI, loading/empty/error states, clear currency and rate basis. Default light theme, optional dark mode.
- Test on PostgreSQL and frontend build; establish backup/restore, monitoring and operational readiness. Proposed performance targets, expected scale, RPO/RTO and retention are to be agreed; do not claim an untested SLA.

### Product acceptance gates
- A customer can complete approved onboarding and apply for a product; unauthorised customers/staff cannot access other records. No OTP path exists in initial version.
- Staff can review, verify under approved processes, assess, independently approve, issue offer, obtain acceptance, and disburse only after required checks and confirmed payment.
- Repayments update schedules and balanced financial records, produce receipts and reconcile. Retry or duplicate requests cannot double-post.
- Individual interest adjustment preserves historic records, changes only the selected loan, requires independent approval and applicable consent, and applies once using approved calculation rules.
- Required bureau, payment, verification and messaging operations work under agreed provider/manual arrangements before launch. Not-configured services remain clearly unavailable.
- Client accepts the approved scope following browser UAT; independent technical/security and applicable regulatory review completed, unresolved critical risks block launch.

See Task.md and Roadmap.md for execution and dependencies; Architecture.md for technical design; memory.md for unresolved decisions. Requirements are proposed until approved; this document is not evidence of implemented functionality.
# Implementation update — 2026-12-11

The approved lending administration direction is now reflected in the local implementation: loan overview, product management, product configuration, product details/editing, applications and approvals use dedicated routes rather than product-management modals. Unimplemented later operational modules remain explicitly unavailable in the UI. Product lifecycle and activation remain backend-authoritative.
## Implementation update — 2026-12-11

Loan product setup is now a single-page administrator workflow. Product defaults are distinct from per-application negotiated interest terms, and offer acceptance remains a customer action before disbursement.
## Customer Loan Centre update — 2026-12-13

The customer portal now uses a dedicated Loan Centre and separate customer loan routes. The overview prioritises customer-owned balances, pending applications, offer actions and repayments, while products, applications, offers and active loans have their own pages. The implementation reuses existing database-backed FastAPI services and keeps unavailable financial data explicitly labelled rather than replacing it with demo figures.
## Offer-letter document update — 2026-12-13

An approved offer now has a database-backed, immutable PDF snapshot that customers can view/download before acceptance. The generated document is based on approved Atbridge application/product/offer data, while sample-lender clauses remain disabled pending legal/compliance confirmation. Disbursement continues to require customer acceptance.
