# Public website architecture

The public website uses the existing React + TypeScript + Vite application and its history-based router in `frontend/src/context/AppContext.tsx`. No second routing library was introduced.

`PublicLayout` is the shared public shell. `frontend/src/data/corporateContent.ts` is the single static source for profile-backed corporate copy. `CorporatePages.tsx` and `PublicHomePage.tsx` render that configuration. The public loan catalogue continues to use `fetchPublicProducts`, so product amounts, rates and availability remain database-backed.

The contact form continues to use the existing `POST /api/v1/contact-submissions` workflow. It does not simulate a successful enquiry: errors are shown to the visitor and successful submissions are persisted by the backend.

## Deliberate boundary

Website content management is deferred. Do not add website-content tables, CMS menus, banner management, content approval, FAQ administration or CMS permissions in this phase. This static-content decision does not apply to financial operations, which remain dynamic and protected by the existing module availability, role and permission controls.

## Verification status

- Frontend TypeScript validation and lint pass after the corporate content slice.
- Production build passes with the existing Vite large-chunk warning.
- Service-level route checks cover `/`, `/about`, `/services`, `/how-it-works`, `/faq`, `/contact`, `/loans`, `/login` and `/register`.
- Local Chrome acceptance passed at 1440px, 768px and 390px widths with no horizontal overflow across the public route matrix. Mobile navigation, FAQ expansion and light/dark theme switching were exercised.
- Acceptance captures are stored locally under `doc/acceptance-screenshots/` for review.
- Production domain, deployed OG image, PostgreSQL and live provider verification remain deployment checks and were not claimed locally.
