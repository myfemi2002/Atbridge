# Transactional email delivery

Atbridge uses a database outbox (`email_deliveries`) and one shared delivery service. Registration, password-reset requests, in-app system notifications, and confirmed repayment receipts enqueue transactional messages. A separate worker sends due messages and records provider/message IDs, attempts, failures, delivery status, bounces, and complaints.

## Configuration

Copy the email section from `backend/.env.example` for local development. Local development defaults to `EMAIL_LOCAL_SANDBOX=true`; the worker records messages as `sandboxed` and makes no provider request. Staging and production must set it to `false` only after a sender domain has been verified.

Credentials are server-only environment variables. Never put them in Vite variables, frontend code, logs, screenshots, or committed files. The admin page exposes only whether a provider is configured and its safe health state.

Required variables are `EMAIL_FROM_ADDRESS`, `EMAIL_FROM_NAME`, and the provider credential(s):

- Brevo: `BREVO_API_KEY`
- Mailtrap Email API / Live Sending: `MAILTRAP_API_TOKEN`
- Mailjet: `MAILJET_API_KEY` and `MAILJET_API_SECRET`
- Resend: `RESEND_API_KEY`
- Maileroo: `MAILEROO_API_KEY`
- Unitpost: `UNITPOST_API_KEY`

The default database order proposes Brevo as primary, Mailtrap Live Sending as the first backup, and Mailjet as the second backup. All rows start disabled. An administrator must configure and test a provider before enabling it in the admin page.

## Worker and deployment

Run the worker as a separate long-running process or scheduled process using the same backend environment:

```text
python -m app.email_worker --interval 10
```

For a scheduler, use `python -m app.email_worker --once` every minute. The worker retries temporary provider failures and rate limits. It does not fail over after an ambiguous timeout because the provider may already have accepted the message. Permanent recipient, authentication, configuration, and content errors stop that delivery and remain visible for administrator action.

## Provider setup and DNS

Create a sending domain in each provider dashboard, then complete the provider-generated SPF and DKIM records exactly as shown by that provider. Publish a DMARC policy for the sending domain (start with monitoring, for example `p=none`, and tighten it after observing legitimate traffic). Configure provider webhooks to `POST /api/v1/webhooks/email/{provider}` and set the corresponding server-side webhook secret. The webhook endpoint accepts only an HMAC-SHA256 `X-Webhook-Signature` matching that secret; provider dashboards that use a different signing scheme should be fronted by a verified relay until a provider-specific signature adapter is configured.

Provider references:

- [Brevo transactional email API](https://developers.brevo.com/reference/send-transac-email)
- [Mailtrap Email API](https://api-docs.mailtrap.io/)
- [Mailjet Send API v3.1](https://dev.mailjet.com/email/guides/send-api-v31/)
- [Resend send email API](https://resend.com/docs/api-reference/emails/send-email)
- [Maileroo email API](https://maileroo.com/features/free-email-api)
- [Unitpost email API](https://www.unitpost.com/docs/email/emails)

Before production activation, verify the domain in every provider dashboard, send a test from the admin page, inspect the provider's accepted message ID, and confirm the delivery webhook is received. Live provider credentials and DNS records cannot be verified from this repository alone.
