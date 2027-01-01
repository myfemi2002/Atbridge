from sqlalchemy import select

from .db import Base, SessionLocal, engine
from .models import LoanProduct, User
from .main import seed_access_control
from .module_management import seed_modules
from .security import hash_password
from .config import get_settings
from .email_service import ensure_email_provider_rows
from .communication_service import ensure_communication_defaults


def main() -> None:
    Base.metadata.create_all(bind=engine)
    settings = get_settings()
    password = settings.atbridge_superadmin_password or settings.atbridge_admin_password
    if not password or len(password) < 12:
        raise SystemExit("Set ATBRIDGE_SUPERADMIN_PASSWORD to a password of at least 12 characters before seeding")
    email = settings.atbridge_superadmin_email.strip().lower()
    name_parts = settings.atbridge_superadmin_name.strip().split(maxsplit=1)
    first_name = name_parts[0] if name_parts else "Atbridge"
    last_name = name_parts[1] if len(name_parts) > 1 else "Super Admin"
    with SessionLocal() as db:
        admin = db.scalar(select(User).where(User.email == email))
        if not admin:
            db.add(User(email=email, password_hash=hash_password(password), first_name=first_name, last_name=last_name, role="super_admin", must_change_password=True))
        if not db.scalar(select(LoanProduct).where(LoanProduct.slug == "salary-advance")):
            db.add(LoanProduct(name="Salary Advance", slug="salary-advance", description="Short-term support for verified income earners.", min_amount=50000, max_amount=1000000, annual_rate=20, term_months=6, repayment_frequency="monthly", interest_method="flat", is_published=True))
        db.commit()
        # The production process does not run the development-only FastAPI
        # startup seed. Populate the shared RBAC catalog here so roles,
        # permissions, and their assignments exist before staff use the portal.
        seed_access_control()
        # Production does not run the development-only FastAPI startup seed.
        # Keep the module registry in the deployment bootstrap so a fresh or
        # existing database receives missing modules without resetting operator
        # controlled availability settings.
        seed_modules(db)
        ensure_email_provider_rows(db)
        ensure_communication_defaults(db)
    print("Atbridge admin and baseline data bootstrap completed. Existing admin password was not changed.")


if __name__ == "__main__":
    main()
