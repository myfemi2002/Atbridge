# Development Rules

## Scope and delivery
- Use PRD.md as the product baseline, Roadmap.md for ordering and Task.md for execution. Mark assumptions and unresolved requirements; do not invent client approvals, deadlines or regulatory compliance.
- Build incrementally, with reusable components and a modular monolith first. Inspect existing code before changing it; no wholesale rewrites unless approved.
- Proposed stack: React + TypeScript + Vite, Python FastAPI, SQLAlchemy/Alembic, PostgreSQL. Confirm versions and existing conventions from manifests; pin dependencies and avoid gratuitous upgrades.
- Keep dev, staging and production isolated. Use explicit environment configuration and synthetic test data. Do not transfer another client's data or source without rights.

## Authentication and authorisation
- No OTP screens, endpoints, prompts or flows in initial scope. Password-based login for customers and separate staff login; secure expiring one-time reset links, not OTP codes. Hash passwords using Argon2id; rate limit login/reset and avoid account enumeration.
- Use server-revocable sessions with HttpOnly, Secure (production HTTPS), appropriate SameSite cookies; rotate on authentication/privilege change; enforce expiry and logout. Apply CSRF protection to cookie-authenticated mutations, restricted CORS and server-side validation.
- Enforce permissions on every backend operation; UI menu hiding is not security. Customers see only their own records, agents only assigned records, staff only authorised organisational/branch records. Reject cross-scope access even when IDs are guessed. An active authenticated `super_admin` is the trusted full-administration role, but this does not bypass financial state transitions, customer acceptance, disbursement gates, ownership checks or audit logging.
- Maker-checker applies to configured sensitive operations. For the agreed pre-disbursement application workflow, an authorized officer may save an individual rate and approve the application without individual personnel assignment or a second rate approval. Prevent conflicting approval through transactional checks.

## Financial integrity
- Use Decimal and PostgreSQL NUMERIC or integer minor units; never binary floating-point for money. Agree currency rounding, date conventions, interest method/rate basis, allocation order, fees and penalties before implementation.
- Preserve accepted loan terms and product versions; no retroactive repricing from product edits. Version schedules and agreements. A pre-disbursement individual interest adjustment affects only its target application and records the authenticated actor, reason and before/after values. Active-loan adjustments retain approval, effective date, consent where required, stale-preview protection and ledger reconciliation.
- Double-entry postings balance per transaction and currency. Posted entries are append-only; corrections use linked reversals/adjustments. No direct balance edits or deletion of historical payments.
- Use idempotency keys, unique references, transactional locking and database constraints for financial operations. Test retries, concurrent requests, duplicate webhooks and partial failure.
- Do not mark disbursement/repayment successful before confirmed evidence and reconciliation under the chosen workflow. Distinguish pending, failed, reversed and confirmed states.

## Privacy, integrations and security
- Collect only necessary customer data; mask identity/bank numbers by default. Encrypt sensitive data in transit and at rest with managed access controls; restrict and audit sensitive document access. Store uploads privately; validate file type/size, scan and use authorised short-lived access.
- No passwords, tokens, API secrets, full BVN/NIN or customer documents in logs or repository. Store secrets outside source; maintain a placeholder-only environment example.
- All external integrations default to Not Configured. Use explicit sandbox fixtures, no false verification claims. Verify webhook signatures, replay protection and provider references; use bounded retries and dead-letter/reconciliation workflows.
- Audit critical actions and outcomes, actor, record, reason, before/after masked values, time and correlation ID. Protect logs from ordinary editing/deletion. Audit exports and sensitive lookups.
- Assess applicable licensing, consumer lending, privacy, credit reporting and payroll rules with responsible client/compliance personnel before launch. No claim of legal certification.

## Quality and UI
- Accessible labels, keyboard navigation, focus, contrast, mobile layout, clear currency/interest basis, errors and empty/loading states. No misleading guaranteed approvals or configured integrations.
- Use typed API contracts; backend owns financial calculations and workflow transitions. Frontend estimates are labelled and confirmed by server.
- Use Alembic migrations; verify fresh and upgrade paths on PostgreSQL, include backup and rollback/forward-fix guidance. SQLite may be smoke-only, never a substitute for PostgreSQL security/concurrency tests.
- Require unit, integration, RBAC/ownership, financial invariants and failure path tests. Frontend typecheck/lint/build and relevant tests are mandatory. User-led browser acceptance per milestone; keep repeatable critical end-to-end tests.
- Do not hide failing tests, mock production success or silently relax scope. Report exact executed commands, results, skipped checks and blockers.

## Change management
- Update task status only with evidence; changelog is chronological and factual. Record decisions, not personal data, in memory.md. No fabricated commit, deployment or acceptance records.
- Do not deploy to production or perform irreversible actions without explicit approval. Keep changes reviewable; avoid unrelated refactors and preserve working tree changes.
