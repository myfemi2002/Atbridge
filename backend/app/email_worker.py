"""Process the transactional email outbox.

Run once from a scheduler or continuously as a separate process:
`python -m app.email_worker --once`
"""

import argparse
import time
from datetime import datetime, timezone

from sqlalchemy import select

from .db import SessionLocal
from .email_service import ensure_email_provider_rows, process_delivery
from .models import EmailDelivery, utcnow


def process_pending(limit: int = 50, db=None) -> int:
    owns_session = db is None
    db = db or SessionLocal()
    try:
        now = utcnow()
        deliveries = list(db.scalars(select(EmailDelivery).where(EmailDelivery.status.in_(("queued", "retryable")), (EmailDelivery.next_attempt_at.is_(None) | (EmailDelivery.next_attempt_at <= now))).order_by(EmailDelivery.created_at.asc()).limit(limit)))
        for delivery in deliveries:
            process_delivery(db, delivery)
        db.commit()
        return len(deliveries)
    finally:
        if owns_session:
            db.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Process Atbridge transactional email outbox")
    parser.add_argument("--once", action="store_true")
    parser.add_argument("--interval", type=int, default=10)
    args = parser.parse_args()
    if args.once:
        process_pending()
        return
    while True:
        process_pending()
        time.sleep(max(1, args.interval))


if __name__ == "__main__":
    main()
