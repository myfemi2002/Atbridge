# Property management acceptance status

## Verified in the isolated local SQLite smoke database

- Property creation, verification, publication and customer catalogue access.
- Customer applications, admin approval and exclusive active reservation
  protection.
- Pending, verified, rejected and reversed property payment states.
- Payment idempotency and transaction-reference duplicate protection.
- Customer receipts and statements, including separate verified financing
  funding and outstanding purchase funding.
- Document issuance, handover and sale-finalisation gates.
- Sold-property catalogue exclusion and historical purchaser access.
- Signature-validated media upload and unpublished-media access restriction.
- Property financing balance separation in focused regression coverage.

The latest isolated suite result is `30 passed, 1 skipped`. The skipped test is
the existing PostgreSQL-only concurrency test, which cannot run without an
authenticated isolated PostgreSQL database.

## Service checks

The running local listeners returned HTTP 200 for:

- `http://127.0.0.1:8000/api/v1/health`
- `http://127.0.0.1:8000/api/v1/ready`
- `http://127.0.0.1:8000/docs`
- `http://127.0.0.1:5173/`
- `http://127.0.0.1:5173/secure-atbridge-admin`
- `http://127.0.0.1:5173/login`
- `http://127.0.0.1:5173/admin/property`
- `http://127.0.0.1:5173/property`

These are service-level HTTP checks, not a substitute for visual browser UAT.

## Not executed or blocked

- Real desktop/browser walkthrough across roles and responsive viewports: no
  browser automation or cloud desktop control is available in this session.
- PostgreSQL migration and locking tests: PostgreSQL 18.4 is installed and the
  service is running, but no authenticated isolated `atbridge_test` database or
  secure credential file is configured.
- Backup/restore: the repository contains guarded scripts, but no isolated
  authenticated PostgreSQL source/restore target was available.
- Genuine immersive WebGL panorama: optional enhancement; the current gallery
  truthfully provides a panorama preview and does not label a normal image as a
  360-degree tour.
