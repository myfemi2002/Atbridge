# UI/UX Design — Lending Platform

## 1. Design brief for Google Stitch and implementation
Design a polished, accessible Nigerian fintech website and role-based lending application. Use FinServe as a replaceable working name. Prioritise trust, easy onboarding, readable financial information and fast staff operations. Initial audience: local government employees; do not hardcode eligibility to this category. All sample customers and amounts are fictional. No fake approvals, testimonials or provider connection claims.

## 2. Design system
| Token | Light | Dark (proposed) |
|---|---|---|
| Page background | #F5F7FA | #0B1220 |
| Surface | #FFFFFF | #152236 |
| Primary | #102A43 | #B9D5EF |
| Accent | #059669 | #34D399 |
| Soft accent | #D1FAE5 | #163E35 |
| Text | #334155 | #E2E8F0 |
| Border | #E2E8F0 | #34445B |

Light default; optional dark toggle, persistent preference. Inter or Manrope, 16px base, 14px tables, 12px metadata, 24–32px headings, 4/8px spacing grid, 10–16px corner radius, subtle shadows. Use accessible contrast; adjust green button/text combinations if needed. Consistent icon library, semantic labels and colour plus text for statuses. Keyboard/focus support, reduced motion, explicit validation and 44px touch targets. Mobile-first; no horizontal page overflow. Independently scrolling slim sidebar, sticky header and responsive tables. Avoid decorative clutter and excessive animation.

## 3. Public website
Routes (proposed): `/`, `/about`, `/loan-products`, `/loan-products/:slug`, `/how-it-works`, `/loan-calculator`, `/faq`, `/contact`, `/privacy`, `/terms`.
- Sticky navbar: Home, About, Loan Products, How It Works, Calculator, FAQs, Contact, Login, Get Started.
- Hero: “Financial Support When You Need It Most.” Simple supportive copy, Apply for a Loan and Explore Loan Products; professional Nigerian workplace/lifestyle imagery and illustrative floating repayment card.
- Product cards: name, amount range, rate and basis, tenure, repayment frequency, eligibility, details and apply. No misleading rates or guaranteed approvals.
- Calculator: amount, duration, rate basis/method, fees, estimated periodic repayment, total interest, total repayable. Label estimate; server confirms actual approved terms.
- How it works, eligibility, benefits, FAQs, support CTA and professional footer. Legal copy, actual contacts and branding need client approval. No unverified testimonials or regulatory badges.

## 4. Authentication and onboarding
Routes: `/register`, `/onboarding/:step`, `/registration-success`, `/login`, `/staff/login`, `/forgot-password`, `/reset-password`, `/session-expired`. Separate customer and staff experiences. NO OTP during registration, after registration or login; no OTP fields or screens. Password reset uses a secure expiring link; delivery depends on configured email service. KYC separate from auth.
- Login split-screen desktop, single-column mobile; email or customer ID for customer login, staff identifier per approved policy; password reveal, remember me on trusted devices, reset and registration links. Generic error, loading, expired session, temporarily locked states.
- Onboarding progress bar, Back/Continue, save and resume, optional conditional sections, review/edit and consent. Backend decides completion and permitted actions; do not treat saved draft as verified.

| Step | Fields / UX |
|---|---|
| 1 Account | First/last name, email, phone, password/confirmation, terms/privacy |
| 2 Personal | Other names, DOB, address, state/LGA, relevant personal details and photo where required |
| 3 Employment | Category, local government, department, staff/payroll ID, designation, grade, dates and employment status |
| 4 Financial | Gross/net salary, existing commitments, bank details |
| 5 Documents/KYC | BVN/NIN where required, identity documents, staff ID, payslips, employment letter, proof of address; explain purpose, mask values, private previews |
| 6 Guarantor/next of kin | Conditional fields and authorisation where needed |
| 7 Review | Editable summary, declarations, submit; success screen and dashboard CTA |

Upload UI: allowed types and limits, progress, replace/remove before submission, failure and retry. Avoid collecting unnecessary fields; final requirements subject to privacy review. Staff-assisted onboarding has search/duplicate check and records acting staff.

## 5. Customer portal
Proposed base `/customer`; overview, profile, verification, loan-products, applications, apply, loans, repayments, transactions, offers, documents, notifications, support, settings. Desktop collapsible sidebar; mobile bottom navigation for Overview, Loans, Repayments, Profile with More for secondary actions.
- Overview: welcome, profile completion/KYC status, active loan balance, next due date/amount, progress, recent transactions/applications and quick actions; hide balance toggle. Clearly show pending verification and incomplete profile without implying approval.
- Apply wizard: product → amount/tenure → estimate and terms → documents → review → submit. Status timeline with submitted, review, approved/rejected, offer, acceptance and confirmed disbursement.
- Loan details: contractual rate and basis, principal, fees, interest, repayments, outstanding, schedule versions, next due, statements, offer and amendment history. Show overdue state without confusing outstanding and arrears.
- Repayment: available methods only; manual transfer instructions/evidence upload, pending review, confirmation, receipts. Unconfigured online payment/direct debit/payroll unavailable. Never show demo transactions as real.
- Offer: readable terms, acceptance declaration, accept/decline and PDF; revised offer if rate changes. Notifications and help. Empty/loading/error/success states for every page.

## 6. Staff/admin workspace
Base `/admin` (role guards, distinct staff dashboards/landing views). Sticky top bar: search, breadcrumbs, alerts, profile. Sidebar sections grouped by domain. KPI cards: customers/verified/pending KYC, applications, approvals, active/overdue loans, disbursed, collected, outstanding, interest income; label date filters and definitions. Charts: disbursements vs repayments, portfolio, arrears, product/agent performance. Work queues for approvals, KYC, adjustments, reconciliation and failed integrations.

| Navigation | Screens and important actions |
|---|---|
| Customer Management | Directory with photo/reference, filters, status and Actions menu; add customer; responsive detail tabs for overview, personal, employment, financial/bank, KYC, documents, next of kin, guarantors, applications, loans, transactions, onboarding and audit history; masked sensitive fields |
| Loan Management | Full-width database-backed approval queue with KPI summary, search/filter/pagination, modal product creation, product lifecycle management, package configuration/versioning; application list/review; credit assessment; approvals; offer letters; collateral/guarantors; disbursement; active/settled loans; schedule |
| Individual Interest Adjustment | Search customer, select loan; show original/current rate, method, accrued interest, payments, outstanding; propose type/rate/effective date/reason/evidence; compare before/after, revised schedule, submit/approve/reject/apply and history |
| Repayments & Collections | Record payment, proof review, receipts, reversals, daily collections, agent assignments/remittances and reconciliation |
| Recovery | Ageing, days overdue, follow-up, notes, restructuring, approved waivers, settlement and closure |
| Risk & Compliance | KYC, salary/employment verification, credit enquiries/reporting, exception review, audit trail |
| Local Government & Payroll | Organisations/departments/employees, import preview/errors, salary records, deductions and reconciliation |
| Accounting | Chart of accounts, journal/ledger, bank reconciliation, income/expenses, trial balance, P&L, balance sheet, cash flow |
| Reports | Customer, loan, repayment, overdue, agents, compliance, finance, audit; authorised exports with filters |
| Administration | Staff, roles/permissions, departments, approval levels, settings, branding, notification templates, integration settings, backups/support |

## Registration and onboarding update - 2026-12-22

The customer registration flow now uses the approved two-column onboarding shell: a full-height forest-green progress sidebar on desktop, compact mobile navigation, segmented seven-stage progress, a centered white form card, and the reference typography, spacing, controls and support footer. The same shell is shared by all seven stages and retains dark mode, conditional employment fields, document uploads and review/edit actions. Step 1 contains only account creation; save-and-resume remains available after account creation. Passwords are excluded from onboarding drafts.

### Individual adjustment visual requirements
Two-column before/after preview; effective date, reason, rate basis, current loan version, estimated remaining obligations and customer impact; fixed example before disbursement: ₦500,000 at 20% flat full-term versus 15%, repayments ₦600,000 versus ₦575,000 (fees excluded). Active loans use actual contractual method and remaining obligations. Show separate maker and checker, rejection reason, pending consent, stale preview and duplicate/conflict states. Never overwrite historical payments. Disable impermissible actions and show why.

### Role-specific views
Super Admin: full access to implemented administrative modules; Admin: operations; Loan Officer: application work queue; Credit/Compliance: checks and assessments; Approver: decisions; Accountant: ledger/reconciliation; Agent: assigned customers/collections; Recovery Officer: overdue portfolio; Management: read-only KPIs/reports; Customer: own account. Super Admin access is derived from the trusted backend role, not manually assigned permissions. Ordinary staff remain permission-scoped, and a menu does not grant access.

## 7. Component library and states
Buttons, input/error/help, password field, searchable select, money/rate field with basis, calendar, stepper, status chips, KPI cards, charts with text alternatives, accessible tables/filters/pagination, document upload, drawers, tabs, skeletons, empty states, toasts and confirmation modals (no browser alerts). Use green confirmed, amber pending, red failed/overdue, blue processing, grey inactive/not configured. All risky actions show summary, consequences, reason where required and confirmation; disable duplicate submits. Audit is read-only; no edit/delete. Provider cards start Not Configured with masked credentials, environment, last success, test/configure and logs; sandbox labels explicit.

## 8. Stitch generation order and acceptance
Create design system first, then public homepage/products/calculator, auth/onboarding, customer dashboard/application/repayment, staff dashboard/customer management, loan review/disbursement, adjustment, collections/ledger, compliance/payroll/reports, remaining roles. Generate connected prototype journeys and desktop/mobile variants. Use shared tokens and components; preserve existing functional UI during implementation unless redesign is approved. Check 360px, 768px and desktop widths, keyboard flow, field errors, real empty states, long Nigerian names, currency formatting, role menus and no OTP. A Stitch prototype is not backend or security implementation.
# Implementation update — 2026-12-11

Loan Management uses an expandable sidebar group and dedicated page layouts for overview, products, product wizard, product details, applications and approvals. Modals are reserved for focused lifecycle confirmations; long product configuration forms are full-page, with progress, validation, loading, empty and honest unavailable states.
## Lending UI update — 2026-12-11

The nine-step product wizard is replaced by a compact single-page form with three visible sections and an optional Advanced settings disclosure. Customer loans expose application status and issued offer actions; administrators review individual terms, use the shared role-based approval queue and use a dedicated accepted-offer disbursement queue. Loan Management navigation remains visible independently of operational record counts.
## Customer Loan Centre update — 2026-12-13

Customer Loans now follows the same dedicated-page pattern: an overview page, product catalogue/details, application tracking, offer letters, active loans and repayment/history pages. The customer sidebar Loans group expands into these destinations, keeps the active child highlighted and preserves independent scrolling on smaller screens.
