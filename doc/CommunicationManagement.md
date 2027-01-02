# Communication Management

Atbridge uses one database-backed communication service for transactional in-app
notifications and outbound delivery. Existing email flows continue to use the
transactional email outbox and its Brevo, Mailtrap Live Sending, Mailjet, Resend,
Maileroo and Unitpost adapters. Communication messages are never marketing
messages.

The admin route is `/admin/communication`. It shows upcoming and overdue
repayment obligations from `loan_installments`, real scheduler/worker health,
reminder rules and recent delivery history. The normal dashboard has no manual
worker button: processing is performed by the supervised backend worker. Access
is protected by the dynamic RBAC permissions under the `communication` module.

Customers can manage channel preferences at `/customer/communication`. In-app
notifications remain available through the existing notification centre. Email
suppression is honoured by the shared email service. SMS and WhatsApp remain
not-configured channels until an approved provider, credentials and consent
policy are supplied.

The safe default repayment rules are enabled for in-app delivery and are
evaluated automatically. Email/SMS/WhatsApp remain subject to recipient
preferences, provider configuration and live-outbound authorization. Existing
administrator changes are not overwritten by startup seeding. Local
development remains in the email sandbox.

The worker owns rule evaluation, durable scheduled-message processing and the
transactional email outbox. It uses `communication_automation_state` as a
database lease/heartbeat, so only one worker schedules a job even if a second
process is accidentally started. A stale lease can be recovered after a
restart. `scripts/start-all.ps1` starts the backend, worker and frontend in
development; `backend/start.sh` starts the worker alongside FastAPI in a
deployment. The worker retries its cycle after transient failures and records
degraded health rather than requiring an administrator to intervene.

An emergency pause is available to authorized operators. It suppresses outbound
communication processing but never changes financial records or repayment
balances.

The dashboard refreshes health data periodically for visibility only; it does
not drive the scheduler. A status becomes `offline` when the persisted worker
heartbeat is stale, `degraded` after a failed cycle, and `paused` when an
authorized operator activates emergency pause. The diagnostic run-once API is
retained only for explicitly authorized maintenance and is not shown in the
normal communication workflow.
