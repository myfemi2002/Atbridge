# Security Audit

Audit date: 2026-12-22. This is a code/configuration review plus local automated tests; it is not a penetration test or compliance certification.

## Controls observed

- Passwords use Argon2 hashing; password reset tokens are hashed, expiring and single-use.
- Customer and staff sessions are server-side, revocable and expiry checked. Mutating cookie-authenticated endpoints require CSRF validation.
- Backend permission and role checks protect sensitive operations; UI hiding is not the only control. Super Admin is handled explicitly, but financial integrity controls still apply.
- Customer-facing loan/KYC/document queries include ownership checks in the reviewed endpoints.
- Sensitive identity fields are encrypted/masked through the privacy helpers; document storage is private in development.
- Login throttling and negative authorization checks are covered by local tests.
- Password-reset requests are now bounded to three per email/IP key per 15-minute window while preserving the same non-enumerating 202 response.
- Production configuration now rejects SQLite, insecure cookies or an empty field-encryption key when `APP_ENV=production`.

## Open findings

| Priority | Finding | Required action |
|---|---|---|
| P0 | No verified production HTTPS, secure cookie, secret-management or encryption-key rotation setup | Configure managed secrets, TLS, `COOKIE_SECURE=true`, key custody/rotation and verify in staging |
| P1 | Password-reset delivery, provider webhooks and document malware scanning are not configured | Select approved providers and add signed/replay-protected adapters, retries and quarantine workflow |
| P1 | PostgreSQL row-level locking/isolation and concurrent duplicate-request behaviour are unverified | Execute disposable PostgreSQL security/concurrency tests |
| P1 | No dependency vulnerability scan or external penetration test was run | Run approved SCA, secret scan and penetration review before launch |
| P1 | Audit-event immutability/correlation-ID enforcement is not proven at database/infrastructure level | Add append-only database policy, correlation IDs and protected export/retention controls |
| P2 | CORS and session settings are environment-driven but production values are not evidenced | Restrict origins to the deployed frontend and verify SameSite/secure cookie behaviour |
| P1 | General API rate limiting beyond login and password-reset endpoints is not implemented | Add an approved edge/API-gateway rate-limit policy before public production exposure |

No secrets, production data, provider calls or customer documents were accessed during this audit.
