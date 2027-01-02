# Communication scheduling and operations

The communication worker performs two steps: it evaluates enabled rules against
the authoritative loan installment schedule, then processes due scheduled
messages. Email is handed to the existing transactional email outbox, whose
worker performs provider selection, retry and safe failover. An ambiguous
provider timeout is never automatically sent through a backup.

The normal deployment operation is the supervised
`python -m app.communication_worker --interval 30` process started by
`backend/start.sh`. It evaluates rules, schedules eligible obligations,
processes due messages and then processes the existing email outbox. Its
database-backed lease in `communication_automation_state` prevents duplicate
evaluation when more than one worker is briefly present, and its heartbeat is
shown on the communication dashboard. The process continues after a transient
cycle failure and recovers scheduled work after a restart.

Monitor `communication_scheduled_messages`, `communication_messages`,
`email_deliveries` and `communication_automation_state` for queued, failed,
suppressed and reconciliation-required states. Do not enable live outbound communication until provider domain
verification, webhook validation, recipient consent and test sends are complete.

## Rule behaviour

The seeded repayment rules are enabled for automatic evaluation, but their
`live_outbound_enabled` flag remains false. In local development the email
sandbox records the dispatch without reaching a real recipient. In staging or
production an administrator must explicitly authorize live outbound delivery
after provider testing. Existing rule edits are never overwritten by startup
seeding.

The upcoming rule evaluates each outstanding installment from three days before
its due date through the day before it is due. A separate due-today rule handles
the due date, and the overdue rule applies the configured aging and frequency.
Each occurrence is protected by a database uniqueness constraint. Before a
queued message is dispatched, verified installment allocations are read again;
fully paid obligations are suppressed, partial payments update the remaining
amount, and pending verification holds the reminder for reassessment.

Birthday greetings use the customer profile date of birth and one annual
idempotency key per customer. Administrators can add approved special days from
the communication API using the `communication.rules.manage` permission; the
same durable scheduling and preference checks apply.
