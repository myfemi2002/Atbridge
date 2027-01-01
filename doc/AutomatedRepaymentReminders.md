# Automated repayment reminders

Reminder classification is read-only over the financial schedule. For each
active loan installment, the service computes scheduled amount minus recorded
paid fields and classifies it as `paid`, `upcoming` or `overdue`. It does not
change balances, post repayments or infer payment from an unverified external
event.

The seeded rules are:

- Repayment due soon: three days before the due date, 08:00 Africa/Lagos.
- Overdue repayment follow-up: daily after the configured aging threshold,
  08:00 Africa/Lagos.

Both rules are disabled until an authorised operator enables them. Rule runs and
scheduled messages have idempotency keys so a worker retry does not duplicate an
obligation occurrence. Recipient preferences, email suppression and quiet-hour
policy must be respected before delivery. A scheduled message records channels,
attempts, provider/message identifiers and safe errors.

Run the worker separately from the web process:

```text
python -m app.communication_worker --once
python -m app.communication_worker --interval 30
```
