"""Transactional email templates owned by the application."""

from html import escape

from .config import Settings


def registration_welcome_email(settings: Settings, first_name: str | None) -> tuple[str, str, str]:
    """Build the customer registration welcome email and both body formats."""

    base_url = settings.email_public_base_url.rstrip("/")
    dashboard_url = f"{base_url}/dashboard"
    support_url = f"{base_url}/customer/support"
    logo_url = f"{base_url}/brand/atbridge-logo-horizontal.webp"
    display_name = (first_name or "there").strip() or "there"
    html_name = escape(display_name)
    subject = "Welcome to Atbridge Loan"

    html = f"""<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{escape(subject)}</title>
  </head>
  <body style="margin:0;background:#f4f7fb;color:#10234b;font-family:Arial,Helvetica,sans-serif;">
    <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="background:#f4f7fb;padding:28px 12px;">
      <tr><td align="center">
        <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="max-width:600px;background:#ffffff;border:1px solid #dbe4ef;border-radius:14px;overflow:hidden;">
          <tr><td style="background:#102b68;padding:24px 28px;">
            <img src="{escape(logo_url)}" width="220" alt="Atbridge Technologies Limited" style="display:block;width:220px;max-width:100%;height:auto;background:#ffffff;border-radius:6px;padding:6px;">
          </td></tr>
          <tr><td style="padding:34px 28px 24px;">
            <p style="margin:0 0 18px;font-size:18px;line-height:1.5;color:#10234b;">Hi {html_name},</p>
            <h1 style="margin:0 0 16px;font-size:28px;line-height:1.2;color:#10234b;">Welcome to Atbridge Loan</h1>
            <p style="margin:0 0 18px;font-size:16px;line-height:1.7;color:#445778;">Your Atbridge account has been created successfully. Complete your profile to continue with your onboarding.</p>
            <table role="presentation" cellspacing="0" cellpadding="0" style="margin:24px 0 30px;"><tr><td style="border-radius:7px;background:#c5f02b;">
              <a href="{escape(dashboard_url)}" style="display:inline-block;padding:14px 22px;color:#10234b;text-decoration:none;font-weight:700;font-size:15px;">Complete My Profile</a>
            </td></tr></table>
            <div style="border-top:1px solid #e5ebf3;padding-top:22px;">
              <h2 style="margin:0 0 8px;font-size:18px;color:#10234b;">Need assistance?</h2>
              <p style="margin:0 0 8px;font-size:15px;line-height:1.7;color:#445778;">Our customer support team is here to help.<br>Log in to your Atbridge account and visit the Help &amp; Support section.</p>
              <a href="{escape(support_url)}" style="color:#0b765c;font-weight:700;text-decoration:underline;font-size:15px;">Contact Support</a>
            </div>
          </td></tr>
          <tr><td style="background:#102b68;padding:18px 28px;color:#ffffff;font-size:12px;line-height:1.5;">&copy; Atbridge Loan. All rights reserved.</td></tr>
        </table>
      </td></tr>
    </table>
  </body>
</html>"""

    text = f"""Hi {display_name},

Welcome to Atbridge Loan.

Your Atbridge account has been created successfully. Complete your profile to continue with your onboarding.

Complete My Profile: {dashboard_url}

Need assistance?
Our customer support team is here to help.
Log in to your Atbridge account and visit the Help & Support section.

Contact Support: {support_url}

(c) Atbridge Loan. All rights reserved.
"""
    return subject, html, text
