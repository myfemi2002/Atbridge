# Unified Staff and Collection Management

Collection agents use the existing staff authentication and administration portal. There is no separate collection-agent login, mobile application or duplicate password store.

## Implemented architecture

- `collection_agent_profiles` links one collection responsibility to an existing `users` row. It stores the agent reference, branch, authorised branch list, supervisor and active flag.
- Existing `roles`, `permissions` and `user_roles` remain the source of truth. A staff member can hold multiple roles through `user_roles`.
- `collection_assignments` continues to preserve customer/loan assignments and historical records.
- Existing repayment allocation, verification, receipt and ledger services are reused. Collection submissions never use a second allocation engine.
- Agent-held remittance liability is calculated only from confirmed `agent_collection` payments. Direct bank/POS payments are not silently treated as cash held by an agent.

## Staff workflow

1. Sign in through `http://127.0.0.1:5173/secure-atbridge-admin`.
2. Open Staff & Roles and assign one or more configurable roles to an existing staff account.
3. Open Collection Management and link an existing staff account as a collection agent. Linking does not create credentials.
4. Assign active customers or loans. Collection agents can only query their active assignments.
5. The agent records a collection through the existing repayment endpoint. Idempotency and assignment checks are applied server-side.
6. Non-cash channels remain pending verification according to repayment settings. Confirmed payments are the only payments available for receipts and remittance liability.
7. The agent submits a remittance. Finance/authorised reviewers verify or reject it; an agent cannot verify their own remittance and duplicate/over-remittance is rejected.

## Permissions

The `collections.*` permission family covers dashboard, assigned customers/loans, recording, history, receipts, agent administration, remittances and reporting. The Collection Agent role receives only operational self-scope permissions. It does not receive loan approval, disbursement, interest adjustment, reversal, staff-management or settings permissions by default. Super Admin retains full access.

Backend endpoints enforce permissions and assignment scope; frontend menu visibility is not a security control. Branch fields are stored on collection profiles and assignments. A production branch master and branch-transfer policy still need to be configured before branch-level enforcement can be treated as complete.

## URLs

- Admin login: `http://127.0.0.1:5173/secure-atbridge-admin`
- Staff and roles: `http://127.0.0.1:5173/admin/staff`
- Collection dashboard: `http://127.0.0.1:5173/admin/collections`
- Assigned customers: `http://127.0.0.1:5173/admin/collections/assigned-customers`
- Daily collections: `http://127.0.0.1:5173/admin/collections/daily`
- Record collection: `http://127.0.0.1:5173/admin/collections/record`
- Collection history: `http://127.0.0.1:5173/admin/collections/history`
- Payment receipts: `http://127.0.0.1:5173/admin/collections/receipts`
- My remittances: `http://127.0.0.1:5173/admin/collections/remittances`
- Performance: `http://127.0.0.1:5173/admin/collections/performance`
- Existing agent administration: `http://127.0.0.1:5173/admin/repayments/agents`
- Existing remittance review: `http://127.0.0.1:5173/admin/repayments/agent-remittances`

## Validation and limitations

The additive Alembic migration `q3r4s5t6u7v8_unified_collection_staff.py` was applied to the local SQLite smoke database. Backend tests pass, including staff-linking, duplicate-link prevention, permission hydration and restricted repayment-dashboard access. Frontend production build passes.

PostgreSQL execution, browser acceptance at mobile/tablet breakpoints, a production branch master, proof-of-payment storage policy, accounting clearing-account mappings and external notification providers remain configuration/release dependencies. No production readiness is claimed from SQLite-only validation.
