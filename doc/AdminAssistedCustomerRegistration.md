# Admin-assisted customer registration

Authorized staff can use `/admin/customers/create` to create a customer account. The account is marked `ADMIN_ASSISTED`, records the creating administrator and branch, and receives a single-use, 30-minute activation link. The customer chooses their own password; no plaintext password is generated or sent.

Incomplete records are available at `/admin/customers/incomplete-onboarding` and remain in the same customer directory and onboarding flow as self-registered customers. Staff can save onboarding drafts and continue the existing customer record. Branch scope is enforced by the backend.

Self-registration records `SELF_REGISTERED`. Historical rows remain `LEGACY_UNKNOWN`; their original provenance is never inferred or rewritten.
