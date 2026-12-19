from functools import lru_cache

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

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @property
    def origins(self) -> list[str]:
        return [item.strip() for item in self.frontend_origins.split(",") if item.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
