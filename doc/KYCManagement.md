# KYC Management

The KYC module is a database-backed verification centre integrated with the existing customer, onboarding and document records.

## Routes

- `/admin/kyc` - searchable, paginated verification queue and live summary counts. Filters include category, branch, reviewer, date range, missing documents and verification method.
- `/admin/kyc/{customerId}` - dedicated customer review page with assignment, checklist decisions, document review, information requests, approval/rejection and reverification.
- `/admin/kyc/settings` - configurable, versioned KYC requirements. Requirement versions are available from `GET /api/v1/admin/kyc/configuration/{requirementId}/versions`.
- `/admin/kyc/reports` - live status/category/branch reporting with permission-controlled CSV export.
- `/customer/kyc` - customer-facing status, checklist, information requests, document replacement and resubmission page.

## Workflow

Customer registration and onboarding remain unchanged. Submission creates a persistent review case and snapshots the active category requirements. Staff can assign a reviewer, review each checklist item, preview private supporting documents, mark documents reviewed or rejected, request additional information, start reverification, and approve or reject the KYC case. Customers can see the request, upload replacement document versions, and resubmit without restarting onboarding. Review history, information requests and external-verification records are retained. Expired reviewed documents are marked expired and block verification until replacement evidence or a new reverification cycle is completed.

Approval is blocked until every mandatory checklist item is completed or marked not applicable. Document upload alone never counts as successful verification. External BVN/NIN or AML providers are not fabricated or called unless separately configured.

## Data and audit

The additive migrations `r4s5t6u7v8w9_kyc_management.py`, `s5t6u7v8w9x0_kyc_workflow_history.py` and `t6u7v8w9x0y1_kyc_bvn_mask.py` add review/check metadata, requirement versions, review history, information requests, external verification references, branch scope fields and a separately stored masked BVN suffix. Existing customer documents, onboarding progress and customer profile records are preserved. Replacement uploads create new document versions; prior evidence is not overwritten. Review, document and report actions are written to the existing audit event table.

## Permissions

The module uses the existing staff session/RBAC system. Relevant permissions include `kyc.queue.view`, `kyc.customer.view`, `kyc.review`, `kyc.assign`, `kyc.documents.view`, `kyc.documents.upload`, `kyc.documents.download`, `kyc.documents.verify`, `kyc.documents.reject`, `kyc.identity.view_sensitive`, `kyc.request_information`, `kyc.approve`, `kyc.reject`, `kyc.reverify`, `kyc.configuration.manage`, `kyc.configuration.publish`, `kyc.reports.view`, `kyc.reports.export` and `kyc.audit.view`. Super Admin retains full access; backend checks are enforced independently of frontend visibility. Non-privileged staff with a configured branch are scoped to that branch.

## Outstanding policy and integration work

Institution-approved category-specific requirements, external identity providers, document malware scanning, outbound SMS/email delivery and compliance/AML provider configuration remain operational decisions and are not invented by this implementation. In-app notifications and manual verification are wired; external verification remains unavailable until a provider is configured. The requirement table is versioned and intentionally configurable so policies can be added without rewriting the workflow.

## Validation

- Backend compilation: passed.
- Alembic upgrade to head on the local SQLite database: passed.
- Backend tests: `16 passed`.
- Frontend TypeScript validation: passed.
- Frontend production build: passed; Vite reports the existing large-chunk warning only.
- Local route checks: frontend `/`, `/admin/kyc` and `/customer/kyc` returned 200; protected KYC API routes returned 401 without a session.

PostgreSQL-specific validation has not been performed in this local SQLite environment.
