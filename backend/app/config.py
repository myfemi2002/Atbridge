from functools import lru_cache
from urllib.parse import urlparse

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Atbridge Loan API"
    app_env: str = "development"
    database_url: str = "sqlite:///./atbridge_loan_smoke.sqlite3"
    allow_sqlite_smoke: bool = True
    session_ttl_hours: int = 12
    cookie_secure: bool = False
    frontend_origins: str = "http://127.0.0.1:5173,http://localhost:5173"
    atbridge_admin_password: str | None = None
    atbridge_superadmin_email: str = "admin@atbridge.local"
    atbridge_superadmin_name: str = "Atbridge Super Admin"
    atbridge_superadmin_password: str | None = None
    document_storage_path: str = "./private_uploads"
    max_document_size_bytes: int = 10 * 1024 * 1024
    field_encryption_key: str = ""
    offer_letter_company_name: str = "Service Connect Limited"
    offer_letter_company_address: str = ""
    offer_letter_company_phone: str = ""
    offer_letter_company_email: str = ""
    offer_letter_signatory_name: str = "Obinna Obiekwe"
    offer_letter_signatory_title: str = "Managing Director"
    offer_letter_validity_days: int | None = 4
    offer_letter_template_version: str = "service-connect-time-loan-v1"
    offer_letter_live_enabled: bool = False
    email_local_sandbox: bool = True
    email_from_address: str = "no-reply@atbridge.local"
    email_from_name: str = "Atbridge Loan"
    email_reply_to: str = ""
    email_public_base_url: str = "http://127.0.0.1:5173"
    brevo_api_key: str = ""
    mailtrap_api_token: str = ""
    mailjet_api_key: str = ""
    mailjet_api_secret: str = ""
    resend_api_key: str = ""
    maileroo_api_key: str = ""
    unitpost_api_key: str = ""
    brevo_webhook_secret: str = ""
    mailtrap_webhook_secret: str = ""
    mailjet_webhook_secret: str = ""
    resend_webhook_secret: str = ""
    maileroo_webhook_secret: str = ""
    unitpost_webhook_secret: str = ""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @model_validator(mode="after")
    def validate_production_safety(self):
        if self.app_env.lower() in {"production", "prod"}:
            if self.database_url.lower().startswith("sqlite") or self.allow_sqlite_smoke:
                raise ValueError("Production requires PostgreSQL and ALLOW_SQLITE_SMOKE=false")
            if not self.cookie_secure:
                raise ValueError("Production requires COOKIE_SECURE=true")
            if not self.field_encryption_key:
                raise ValueError("Production requires FIELD_ENCRYPTION_KEY")
        return self

    @property
    def origins(self) -> list[str]:
        return [item.strip() for item in self.frontend_origins.split(",") if item.strip()]

    @property
    def session_cookie_secure(self) -> bool:
        """Use secure cookies whenever the configured browser origin is HTTPS.

        Northflank serves the frontend and API from different HTTPS origins.  In
        that setup a session cookie must be Secure and SameSite=None so browser
        fetch requests can carry it from the frontend to the API.  Local HTTP
        development keeps the explicit COOKIE_SECURE setting and does not get
        the cross-origin cookie policy automatically.
        """
        return self.cookie_secure or any(urlparse(origin).scheme == "https" for origin in self.origins)

    @property
    def session_cookie_samesite(self) -> str:
        return "none" if self.session_cookie_secure else "lax"


@lru_cache
def get_settings() -> Settings:
    return Settings()
