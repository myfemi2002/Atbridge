import base64
import hashlib
import hmac

from cryptography.fernet import Fernet

from .config import get_settings


def _key_material() -> bytes:
    settings = get_settings()
    configured = settings.field_encryption_key or "atbridge-development-only-field-key"
    return hashlib.sha256(configured.encode("utf-8")).digest()


def _fernet() -> Fernet:
    return Fernet(base64.urlsafe_b64encode(_key_material()))


def encrypt_field(value: str | None) -> str | None:
    if not value:
        return None
    return _fernet().encrypt(value.encode("utf-8")).decode("ascii")


def decrypt_field(value: str | None) -> str | None:
    if not value:
        return None
    return _fernet().decrypt(value.encode("ascii")).decode("utf-8")


def lookup_digest(value: str | None) -> str | None:
    if not value:
        return None
    return hmac.new(_key_material(), value.encode("utf-8"), hashlib.sha256).hexdigest()
