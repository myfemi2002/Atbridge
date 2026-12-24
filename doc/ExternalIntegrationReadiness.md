# External Integration Readiness

All external integrations remain disabled unless Atbridge approves a provider, supplies credentials through managed secrets and completes sandbox testing. No live provider call or success is claimed by this audit.

| Integration | Purpose | Current status | Required before production |
|---|---|---|---|
| Payment/bank gateway | Receive or initiate authorised payments | Not configured | Provider, credentials, signed webhooks, replay protection and reconciliation |
| Bank transaction service | Statement feeds and transaction evidence | Manual CSV/XLSX import only | Provider sandbox, duplicate/retry handling and exception queue |
| BVN/NIN verification | Identity verification | Not configured | Approved KYC provider, consent, masking, failure/manual-review workflow |
| Credit bureau | Enquiries/reporting | Not configured | Contract, sandbox, correction and audit workflow |
| Payroll/employment | Salary/employment verification | Not configured | Employer agreement, credential scope and fallback process |
| Email/SMS | Reset links and notifications | Not configured | Approved templates, provider, delivery/retry logs and privacy review |
| Malware scanning | Uploaded document screening | Not configured | Private quarantine/scanning workflow before document availability |

For every provider record purpose, owner, credentials location, sandbox status, production status, error handling, retry/dead-letter behavior, webhook verification and reconciliation responsibility. Do not add fake responses to make UAT pass.
