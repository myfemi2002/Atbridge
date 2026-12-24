# Production Release Checklist

The system remains **NOT READY** until every applicable critical item has evidence and an owner’s approval.

## Technical

- [ ] PostgreSQL fresh and upgrade migrations pass; revision recorded.
- [ ] PostgreSQL financial, precision, foreign-key and concurrency tests pass.
- [ ] Frontend lint/build and backend regression tests pass from the release commit.
- [ ] Health/readiness, CSRF, authorization, ownership and session-revocation checks pass.
- [ ] No unresolved P0/P1 security or financial defects.

## Financial

- [ ] Atbridge approves chart of accounts, event mappings, periods, currency and classifications.
- [ ] Loan, repayment, settlement, reversal and reconciliation totals are reconciled.
- [ ] GL integrity report has no unexplained blocking exceptions.
- [ ] Formal statements are labelled final only after approved classifications and opening balances.

## Security

- [ ] Managed secrets, encryption keys, HTTPS and secure cookies are configured.
- [ ] Dependency/security assessment is complete and findings resolved or accepted.
- [ ] Private documents, backups and logs are access-controlled and redacted.

## Operations

- [ ] Encrypted backup created and hash-verified.
- [ ] Restore drill completed in an isolated database and storage path.
- [ ] Monitoring, alerting, incident and rollback/forward-fix runbooks are ready.
- [ ] Staging/UAT is isolated from production.

## Institutional

- [ ] Institutional configuration checklist is approved.
- [ ] Required external providers are sandbox-tested and production-configured, or explicitly deferred with an approved operating procedure.
- [ ] Client UAT is complete with signed results.
- [ ] Authorized production release approval is recorded.
