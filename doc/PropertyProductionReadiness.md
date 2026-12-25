# Property production readiness

Completed and verified in the isolated local smoke environment:

- Additive gallery and financing schema migrations `c1d2e3f4a5b6` and
  `d1e2f3a4b5c6`.
- Signature-validated property media upload and authenticated serving.
- Published-media visibility enforcement and active-reservation uniqueness.
- Media metadata, cover/order/enabled controls and customer gallery.
- Exterior rotation controls using ordered administrator-uploaded frames.
- Optional authenticated panorama preview only when a panorama record exists;
  a full immersive viewer remains a separate library/licence decision.
- Existing loan-product property financing options and linked loan applications.
- Verified loan-disbursement allocation to the linked property purchase.
- Financing funding is capped at the outstanding property funding balance.
- Customer statements separate verified property payments from financing
  funding and do not count loan repayments as purchase funding.
- Property reports with accounting mapping readiness warnings.
- Accounting readiness now includes persisted property-specific mapping and
  review issues without inventing or approving mappings.

Validation completed:

- Isolated Alembic upgrade through head `d1e2f3a4b5c6`.
- Full isolated backend suite: `30 passed, 1 skipped`.
- Focused property suite: `3 passed`.
- Frontend TypeScript lint and production build passed; the build emitted the
  existing large-chunk warning.
- Schema inspection confirmed `NUMERIC(14, 2)` currency columns and the active
  reservation partial unique index.

Still requiring an environment with the appropriate credentials or devices:

- Authenticated PostgreSQL migration, concurrency and precision tests. Local
  PostgreSQL 18.4 is running, but credentials and an isolated database are not
  configured.
- Real browser acceptance across staff roles, customer states, mobile and dark
  mode; only HTTP service checks were available in this session.
- Backup/restore execution against an isolated PostgreSQL target.
- Finance approval and activation of property accounting mappings.
- Approved live-property media and any genuine equirectangular panorama files.

## Release classification

**NOT READY.** Local code and isolated SQLite regression checks are passing, but
critical release gates remain unverified: PostgreSQL migration/concurrency,
browser UAT, backup restoration, and institutional Finance approval of property
accounting mappings.
