# Credit Assessment Engine

The credit assessment module is a database-backed, rule-based advisory engine. It does not call external verification services and it does not fabricate income, repayment history, bureau data or approval results.

## Assessment lifecycle

- A customer loan submission automatically creates an immutable loan-specific assessment snapshot.
- Authorized staff can run a general customer assessment, recalculate an assessment, review it, and record an override.
- Each snapshot records the customer category, input reference, policy template/version, financial analysis, verification state, score breakdown, risk flags, missing information and recommendation.
- Historical snapshots are never overwritten by a later policy change or recalculation.

## Policy behavior

Assessment templates and category records are stored in PostgreSQL/SQLite through the normal migration path. The startup seed creates the standard customer-category catalog and one **Starter Credit Assessment (Draft)** example only. It is intentionally not published or used as an approved lending policy. An administrator must configure, assign and publish the institution's criteria before scored recommendations are produced. Published templates are selected by product/category assignment and default flag; a new publication does not unpublish an existing template.

Recommendations are `Eligible`, `Conditionally Eligible`, `Not Eligible` or `Insufficient Information`. Risk levels are `Low`, `Medium`, `High` or `Unassessed`. A negative or conditional recommendation does not silently block approval; if an approving officer proceeds, the backend requires an explicit assessment review and override reason and stores that event in the audit trail.

## Permissions and APIs

- `credit_assessment.view`: dashboard and assessment details
- `credit_assessment.assess`: run an assessment
- `credit_assessment.recalculate`: recalculate from current records
- `credit_assessment.review`: record an assessment review
- `credit_assessment.manage`: broad policy-management access
- `credit_assessment.manage_categories`, `credit_assessment.manage_templates`, `credit_assessment.manage_scoring`, `credit_assessment.manage_risk`, `credit_assessment.manage_verification`: granular configuration access
- `credit_assessment.publish`: publish an approved policy/configuration
- `credit_assessment.view_financial`: view sensitive financial assessment data
- `credit_assessment.override`: override an advisory recommendation during approval
- `credit_assessment.report`: export assessment reports

Admin dashboard: `/admin/credit-assessment`

Configuration routes:

- `/admin/credit-assessment/settings`
- `/admin/credit-assessment/categories`
- `/admin/credit-assessment/templates`
- `/admin/credit-assessment/scoring`
- `/admin/credit-assessment/risk`
- `/admin/credit-assessment/eligibility`
- `/admin/credit-assessment/advisory`
- `/admin/credit-assessment/verification`
- `/admin/credit-assessment/policies`

The dashboard's **Assess Customer** action searches registered customers and supports a general assessment without an application or a loan-specific affordability assessment with proposed product, amount and duration. Independent assessments never create applications, approve loans or issue offers. Assessment snapshots distinguish current database calculations, missing information and policy results.

Configuration records are draft-first and versioned. Scoring rules and risk-classification ranges validate before publication; archived records are unavailable for new assessments. Assessment results retain their input/result snapshot and applicable template version. The assessment report endpoint is `/api/v1/admin/credit-assessments/{id}/report`.

The current local development database is SQLite (`backend/.env`); the migration is PostgreSQL-compatible. Production use still requires the configured PostgreSQL environment, policy approval, external verification adapters and browser/UAT acceptance.
