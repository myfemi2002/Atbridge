# Communication providers and production setup

Transactional email providers are configured in the existing Email Providers
admin page. Credentials remain server-side environment variables and are never
returned by the API or written to logs.

The proposed order is Brevo primary, Mailtrap Email Live Sending backup, and
Mailjet backup. Resend, Maileroo and Unitpost are also supported. A provider
cannot be enabled until its server configuration passes a test. Production must
retain at least one usable enabled provider, and ambiguous timeouts are marked
for reconciliation rather than automatically failing over.

Before enabling a provider in production:

1. Verify the sender domain in the provider dashboard.
2. Publish the provider's SPF and DKIM records exactly as supplied.
3. Publish a DMARC policy for the sender domain, initially monitoring if the
   organisation's email policy requires a staged rollout.
4. Configure the matching `BREVO_API_KEY`, `MAILTRAP_API_TOKEN`,
   `MAILJET_API_KEY`/`MAILJET_API_SECRET`, `RESEND_API_KEY`, `MAILEROO_API_KEY`
   or `UNITPOST_API_KEY`, plus `EMAIL_FROM_ADDRESS` and `EMAIL_FROM_NAME`.
5. Configure and verify provider webhook signatures where delivery, bounce and
   complaint events are enabled.
6. Use the admin test action and confirm the provider dashboard event before
   enabling live traffic.

`EMAIL_LOCAL_SANDBOX=true` must remain enabled for local development. No live
provider credential is committed in this repository. SMS and WhatsApp need a
separate approved provider integration before those channels can be enabled.
