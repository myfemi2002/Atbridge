# Communication Management

Atbridge uses one database-backed communication service for transactional in-app
notifications and outbound delivery. Existing email flows continue to use the
transactional email outbox and its Brevo, Mailtrap Live Sending, Mailjet, Resend,
Maileroo and Unitpost adapters. Communication messages are never marketing
messages.

The admin route is `/admin/communication`. It shows upcoming and overdue
repayment obligations from `loan_installments`, reminder rules, recent delivery
history and a controlled worker-run action. Access is protected by the dynamic
RBAC permissions under the `communication` module.

Customers can manage channel preferences at `/customer/communication`. In-app
notifications remain available through the existing notification centre. Email
suppression is honoured by the shared email service. SMS and WhatsApp remain
not-configured channels until an approved provider, credentials and consent
policy are supplied.

The default repayment rules and templates are seeded disabled. Enabling a rule
does not send immediately from the web request: the worker must be scheduled
with `python -m app.communication_worker --once` or run continuously by the
deployment scheduler. Local development remains in the email sandbox.
