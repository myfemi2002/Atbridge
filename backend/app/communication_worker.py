"""Run communication scheduling and delivery outside the web process.

Examples:
    python -m app.communication_worker --once
    python -m app.communication_worker --interval 30
"""

import argparse
import time

from .communication_service import ensure_communication_defaults, process_due_messages, run_enabled_rules
from .db import SessionLocal


def process_once(limit: int = 50) -> tuple[int, int]:
    db = SessionLocal()
    try:
        ensure_communication_defaults(db)
        created = run_enabled_rules(db, limit=limit)
        processed = process_due_messages(db, limit=limit)
        return created, processed
    finally:
        db.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Process Atbridge communication rules and scheduled messages")
    parser.add_argument("--once", action="store_true")
    parser.add_argument("--interval", type=int, default=30)
    args = parser.parse_args()
    if args.once:
        process_once()
        return
    while True:
        process_once()
        time.sleep(max(5, args.interval))


if __name__ == "__main__":
    main()
