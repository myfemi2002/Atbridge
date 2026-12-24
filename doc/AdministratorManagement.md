# Administrator Management

The admin portal now exposes a dedicated Administration section using the existing `users`, `staff_profiles`, `roles`, `permissions`, `user_roles`, `role_permissions`, sessions and audit tables.

## Portal workflow

- Sign in at `/secure-atbridge-admin`.
- Open `/admin/administrators` to search and page through staff accounts. Summary cards use live database records.
- Open `/admin/administrators/create` to create an internal account with only full name, phone, email and password. Roles are loaded from the database and can be assigned in multiples.
- Open `/admin/roles` to review supported permissions grouped by module and update role permissions when authorised.

## Security controls

- Administrator operations reuse the existing staff session and CSRF protection; there is no second authentication system.
- Only existing staff/RBAC permissions are used for navigation (`staff.view`, `staff.create`, `staff.roles.assign`, `roles.manage`). Backend checks remain authoritative.
- Duplicate email addresses are rejected and passwords are hashed with the existing security service.
- Assigning `super_admin` is restricted to a Super Administrator.
- Resetting a password or deactivating an account revokes active sessions. The last active Super Administrator cannot be deactivated.
- Administrator creation, role changes, password resets, status changes and other account activity are written to the audit trail without passwords or hashes.

## Acceptance testing

1. Log in as a Super Administrator.
2. Confirm the three Administration links are visible.
3. Create an administrator with and without a role; confirm the no-role account has no privileged role assignment.
4. Search and filter the directory, assign multiple roles, and confirm the row updates.
5. Reset a password and verify existing sessions are revoked.
6. Deactivate and reactivate an account; verify login is blocked while inactive.
7. Attempt to deactivate the final active Super Administrator; confirm the API returns `409`.
8. Review the audit events endpoint for administrator actions.

## Validation

Backend regression coverage is in `backend/tests/test_administrator_management.py`. Run `python -m pytest -q` from `backend`; run `npm.cmd run build` from `frontend` for the production TypeScript/Vite build.
