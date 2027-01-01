# Communication scheduling and operations

The communication worker performs two steps: it evaluates enabled rules against
the authoritative loan installment schedule, then processes due scheduled
messages. Email is handed to the existing transactional email outbox, whose
worker performs provider selection, retry and safe failover. An ambiguous
provider timeout is never automatically sent through a backup.

Recommended deployment operation is a single scheduler/worker process per
environment, with database-backed idempotency retained across restarts. Monitor
`communication_scheduled_messages`, `communication_messages` and
`email_deliveries` for queued, failed, suppressed and reconciliation-required
states. Do not enable live outbound communication until provider domain
verification, webhook validation, recipient consent and test sends are complete.
