from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timezone
from decimal import Decimal
from uuid import uuid4

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.config import get_settings
from app.db import SessionLocal
from app.models import JournalEntry, JournalLine, LedgerAccount


def test_posted_journal_source_is_unique_under_concurrent_commits():
    if get_settings().database_url.lower().startswith("sqlite"):
        pytest.skip("PostgreSQL-only concurrency test; SQLite is smoke-test-only")

    source_id = f"concurrency-{uuid4().hex}"
    with SessionLocal() as db:
        account = db.scalar(select(LedgerAccount).where(LedgerAccount.code == "1000"))
        if not account:
            pytest.fail("The accounting seed must create the cash account before PostgreSQL validation")
        account_id = account.id

    def insert_duplicate() -> str:
        with SessionLocal() as db:
            entry = JournalEntry(reference=f"JRN-{uuid4().hex[:20]}", description="Synthetic concurrent idempotency test", source_type="test", source_id=source_id, status="posted", posting_date=date.today().isoformat(), posted_at=datetime.now(timezone.utc))
            db.add(entry)
            db.flush()
            db.add_all([
                JournalLine(journal_entry_id=entry.id, account_id=account_id, debit=Decimal("10.00"), credit=Decimal("0.00")),
                JournalLine(journal_entry_id=entry.id, account_id=account_id, debit=Decimal("0.00"), credit=Decimal("10.00")),
            ])
            try:
                db.commit()
                return "committed"
            except IntegrityError:
                db.rollback()
                return "rejected"

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _: insert_duplicate(), range(2)))
    assert sorted(results) == ["committed", "rejected"]
