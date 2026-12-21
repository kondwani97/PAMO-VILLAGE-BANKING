"""Background jobs: a registry of every job plus one safe way to run them.

Each job module (approval_expiry.py, ...) defines  run(session) -> dict  that does its database
work and returns a small summary. Jobs never commit; run_job() commits or rolls back for them.
"""
import logging
import zlib
from datetime import datetime, timezone
from importlib import import_module

from sqlalchemy import text

from ..extensions import db

log = logging.getLogger(__name__)

# name -> what it does and when the scheduler runs it (times are Africa/Lusaka)
JOBS = {
    "approval_expiry": {
        "description": "Expire payout requests that were not fully approved in time",
        "interval": {"hours": 1},
    },
    "pending_payment_check": {
        "description": "Ask the payment provider about payments still pending",
        "interval": {"minutes": 5},
    },
    "due_reminders": {
        "description": "Remind members of contributions and instalments that are due soon",
        "cron": {"hour": 8, "minute": 0},
    },
    "escalation_ageing": {
        "description": "Flag open escalation cases that are past the agreed turnaround",
        "cron": {"hour": 7, "minute": 0},
    },
    "overdue_detection": {
        "description": "Mark unpaid instalments and loans as overdue",
        "cron": {"hour": 1, "minute": 0},
    },
    "reconciliation": {
        "description": "Compare the ledger with the payment provider's statement",
        "cron": {"hour": 2, "minute": 0},
    },
    "cycle_closeout": {
        "description": "Start close-out for groups that reached their end date",
        "cron": {"hour": 3, "minute": 0},
    },
}

LAST_RUNS = {}  # name -> result of the most recent run in this process


def _lock_key(name: str) -> int:
    return zlib.crc32(f"pamo_job:{name}".encode())


def run_job(name: str) -> dict:
    """Run one job in a single transaction. A database lock stops two copies running at once."""
    if name not in JOBS:
        raise KeyError(name)

    result = {"job": name, "started_at": datetime.now(timezone.utc).isoformat()}
    try:
        func = getattr(import_module(f".{name}", __name__), "run", None)
        if func is None:
            result["status"] = "not_implemented"
        else:
            locked = db.session.execute(
                text("SELECT pg_try_advisory_xact_lock(:k)"), {"k": _lock_key(name)}).scalar()
            if not locked:
                result.update(status="skipped", detail="already running elsewhere")
            else:
                summary = func(db.session) or {}
                db.session.commit()
                result.update(status="ok", **summary)
    except Exception as exc:  # a failing job must never crash the app or the scheduler
        db.session.rollback()
        log.exception("Job %s failed", name)
        result.update(status="error", error=str(exc))
    finally:
        db.session.remove()

    result["finished_at"] = datetime.now(timezone.utc).isoformat()
    LAST_RUNS[name] = result
    log.info("Job %s finished: %s", name, result["status"])
    return result