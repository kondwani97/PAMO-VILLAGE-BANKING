"""Ask the payment provider about payments that are still 'pending'.

Normally the provider tells us by webhook. This job catches the ones whose webhook never arrived.
- Only payments older than 2 minutes are checked (give the webhook a chance first).
- Succeeded/failed results are recorded through payment_service (safe to repeat).
- A provider error on one payment is counted and skipped; the rest carry on.
- Payments still pending after 24 hours are only counted and reported, never changed, because money
  may have moved. Payments with no provider reference are counted as orphaned.
"""
import logging

from sqlalchemy import text

from ..payments import get_provider, ProviderError
from ..services.payment_service import apply_provider_status

log = logging.getLogger(__name__)

MIN_AGE_MINUTES = 2
BATCH_SIZE = 100

PICK = text("""
    SELECT id, provider_ref FROM payments
     WHERE status = 'pending' AND provider_ref IS NOT NULL
       AND created_at < now() - make_interval(mins => :mins)
     ORDER BY created_at
     LIMIT :n
       FOR UPDATE SKIP LOCKED
""")
COUNTS = text("""
    SELECT count(*) FILTER (WHERE provider_ref IS NOT NULL AND created_at < now() - interval '24 hours') AS stuck,
           count(*) FILTER (WHERE provider_ref IS NULL AND created_at < now() - interval '1 hour')       AS orphaned
      FROM payments WHERE status = 'pending'
""")


def run(session):
    provider = get_provider()
    rows = session.execute(PICK, {"mins": MIN_AGE_MINUTES, "n": BATCH_SIZE}).mappings().all()

    succeeded = failed = still_pending = errors = 0
    for row in rows:
        try:
            result = provider.get_status(row["provider_ref"])
        except ProviderError as exc:
            errors += 1
            log.warning("Could not check payment %s: %s", row["id"], exc)
            continue
        if result.status == "pending":
            still_pending += 1
            continue
        with session.begin_nested():  # one bad payment must not undo the others
            if apply_provider_status(session, row["id"], result.status, result.reason):
                if result.status == "succeeded":
                    succeeded += 1
                else:
                    failed += 1

    counts = session.execute(COUNTS).mappings().one()
    return {
        "checked": len(rows),
        "succeeded": succeeded,
        "failed": failed,
        "still_pending": still_pending,
        "provider_errors": errors,
        "stuck_over_24h": int(counts["stuck"]),
        "orphaned_without_reference": int(counts["orphaned"]),
    }