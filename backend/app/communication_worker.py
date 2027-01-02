"""Run communication scheduling and delivery outside the web process.

Examples:
    python -m app.communication_worker --once
    python -m app.communication_worker --interval 30
"""

import argparse
import os
import socket
import time
import uuid

from .communication_service import acquire_worker_lease, automation_state, ensure_communication_defaults, heartbeat, process_due_messages, run_enabled_rules
from .db import SessionLocal
from .email_worker import process_pending as process_email_pending
from .models import utcnow


def process_once(limit: int = 50, worker_id: str | None = None) -> tuple[int, int, int]:
    worker_id = worker_id or f"{socket.gethostname()}:{os.getpid()}:{uuid.uuid4().hex[:8]}"
    db = SessionLocal()
    try:
        ensure_communication_defaults(db)
        if not acquire_worker_lease(db, worker_id):
            return 0, 0, 0
        created = run_enabled_rules(db, limit=limit)
        processed = process_due_messages(db, limit=limit)
        email_processed = process_email_pending(limit=limit, db=db)
        state = automation_state(db)
        state.last_job_processed_at = utcnow() if processed or email_processed else state.last_job_processed_at
        state.last_error = None
        db.commit()
        heartbeat(db, worker_id, next_evaluation_at=utcnow())
        return created, processed, email_processed
    except Exception as exc:
        db.rollback()
        try:
            heartbeat(db, worker_id, error="Communication worker cycle failed")
        except Exception:
            db.rollback()
        raise
    finally:
        db.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Process Atbridge communication rules and scheduled messages")
    parser.add_argument("--once", action="store_true", help="Run one supervised cycle for diagnostics; not required for normal operation")
    parser.add_argument("--interval", type=int, default=30)
    args = parser.parse_args()
    if args.once:
        process_once()
        return
    while True:
        try:
            process_once()
        except Exception as exc:
            # Keep the service alive for transient database/provider failures;
            # the durable heartbeat is updated before the next retry and the
            # dashboard reports the degraded state without exposing secrets.
            print(f"communication worker cycle failed: {type(exc).__name__}", flush=True)
            time.sleep(5)
            continue
        time.sleep(max(5, args.interval))


if __name__ == "__main__":
    main()
