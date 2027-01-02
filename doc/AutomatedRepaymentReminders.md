# Automated repayment reminders

Reminder classification is read-only over the financial schedule. For each
active loan installment, the service computes scheduled amount minus recorded
paid fields and classifies it as `paid`, `upcoming` or `overdue`. It does not
change balances, post repayments or infer payment from an unverified external
event.

The seeded rules are enabled for automatic in-app evaluation:

- Upcoming repayment reminders: daily from three days before the due date,
  08:00 Africa/Lagos.
- Due-today repayment reminders: evaluated on the due date at 08:00
  Africa/Lagos.
- Overdue repayment reminders: daily after the configured aging threshold,
  08:00 Africa/Lagos.

Live external delivery remains disabled until an authorised operator enables a
rule's live-outbound flag after provider testing. Rule runs and scheduled
messages have database idempotency keys so a worker retry does not duplicate an
obligation occurrence. Recipient preferences, email suppression, quiet-hour
policy, pending payment verification and a final authoritative payment check
are respected before delivery. A scheduled message records channels, attempts,
provider/message identifiers and safe errors.

The normal development stack starts the worker through `scripts/start-all.ps1`.
For a managed deployment, run the worker as a supervised service. The
single-container deployment script starts it alongside FastAPI:

```text
python -m app.communication_worker --once
python -m app.communication_worker --interval 30
```
