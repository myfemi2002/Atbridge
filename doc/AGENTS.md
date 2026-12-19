# AGENTS.md — Lending Platform

## Mission
Build a dedicated, secure, responsive Nigerian lending platform, initially for local government employees. The existing application is a reference only where reuse is authorised. Do not import another client's data, credentials, branding or code without written permission.

## Read before working
Read `rules.md`, `memory.md`, `PRD.md`, `Architecture.md`, `design.md`, `Roadmap.md`, `Task.md`, and `changelog.md`. Inspect the actual repository, configuration, tests and Git status before changing anything. These documents describe a proposed target; do not assume code exists or is complete. Follow any applicable nested AGENTS.md instructions.

## Working protocol
1. Select the next eligible task from Task.md; honour dependencies and approved scope. If asked to work on a different task, record the reason.
2. Identify current files, migrations, routes, test coverage and any relevant prior work. Preserve unrelated changes. Do not overwrite working modules or reset a database.
3. Plan a small end-to-end slice, including permissions, validation, failure states, migration impact and tests. Implement the smallest coherent change; avoid speculative infrastructure.
4. Run relevant backend security/business tests and frontend typecheck, lint, tests and build using the actual repository commands. Use disposable test databases and fictional data. Do not claim a check passed if it was not executed.
5. Update `Task.md`, `memory.md`, and `changelog.md` with actual results and decisions. Update PRD, design or architecture only when an approved requirement or design decision changes. Do not mark a task accepted before its acceptance criteria are satisfied.
6. Report changed files, migrations, test commands/results, exact local URLs, safe demo access instructions, manual test steps, expected outcomes and remaining blockers. User performs browser acceptance; fix reported defects without skipping mandatory automated security checks.

## Logical agent responsibilities
These are responsibilities, not claims of separate running agents. One coding agent may perform all of them.

| Agent | Responsibility | Required handoff |
|---|---|---|
| Product/Planner | Requirements, dependencies, priorities and acceptance criteria | Task IDs, unresolved decisions |
| UI/UX | Stitch-derived design system, responsive pages, accessibility and states | Screen list, reusable components, prototype limitations |
| Backend | FastAPI services, validation, workflow, permissions and APIs | API contracts, tests, migrations |
| Frontend | React/TypeScript routes, forms and API integration | Actual routes, component tests, browser checklist |
| Database/Finance | PostgreSQL, ledger, schedules, reconciliation and migrations | Invariants, financial test vectors, migration/rollback plan |
| Security/Compliance | Access isolation, authentication, PII controls, audit and release gates | Findings, negative tests, unresolved risks |
| Integration | Provider interfaces, webhooks, retries and reconciliation | Sandbox evidence, provider dependencies, configuration status |
| QA/Release | Regression, end-to-end checks, backups, acceptance and deployment | Evidence, defects, go/no-go recommendation |

## Non-negotiable safeguards
- No OTP at registration, after registration or login. Password reset uses a secure expiring link. Future MFA is not in initial scope; flag any mandatory control conflict as a release blocker.
- No real provider calls unless explicitly authorised and configured. Never fake KYC, credit bureau, payments or payroll success.
- No self-approval, duplicate disbursements, mutable posted ledger entries or retrospective overwriting of loan schedules.
- No secrets, production customer data or personal identity records in code, screenshots, fixtures, logs or memory.md.
- No production deployment, destructive migrations, real money transfers, provider purchases or customer notifications without explicit authority.
- Stop and report blockers involving missing financial rules, regulatory decisions, rights to reuse source code, or unsafe production operations. Continue unrelated safe tasks where possible.
