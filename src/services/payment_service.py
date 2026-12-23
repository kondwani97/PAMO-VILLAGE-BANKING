"""Records the final outcome of a payment. Used by the pending-payment job now, and later by the
webhook route, so both do exactly the same thing. Only a 'pending' payment can change, so calling it
twice for the same payment is harmless.

Still to come (when the ledger and loan services exist): post the ledger entries and update
contributions, repayments and loans when a payment succeeds."""
from sqlalchemy import text

SQL = text("""
WITH upd AS (
    UPDATE payments
       SET status = :status, failure_reason = :reason, updated_at = now()
     WHERE id = :id AND status = 'pending'
    RETURNING id, group_id, user_id, amount, direction, purpose, approval_request_id
),
req AS (
    UPDATE approval_requests ar
       SET status = CASE WHEN :status = 'succeeded' THEN 'completed' ELSE 'failed' END,
           updated_at = now()
      FROM upd
     WHERE ar.id = upd.approval_request_id AND ar.status = 'executing'
    RETURNING ar.id
),
note AS (
    INSERT INTO notifications (user_id, channel, title, body)
    SELECT u.user_id, 'in_app',
           CASE WHEN :status = 'succeeded' THEN 'Payment confirmed' ELSE 'Payment failed' END,
           CASE WHEN :status = 'succeeded'
                THEN 'Your payment of K' || u.amount::text || ' (' || replace(u.purpose, '_', ' ') || ') was confirmed.'
                ELSE 'Your payment of K' || u.amount::text || ' (' || replace(u.purpose, '_', ' ')
                     || ') failed' || COALESCE(': ' || :reason, '') || '.' END
      FROM upd u
     WHERE u.user_id IS NOT NULL
    RETURNING id
),
aud AS (
    INSERT INTO audit_log (action, entity, entity_id, after)
    SELECT 'payment.' || :status, 'payment', u.id::text,
           jsonb_build_object('amount', u.amount, 'direction', u.direction, 'purpose', u.purpose)
      FROM upd u
    RETURNING id
)
SELECT (SELECT count(*) FROM upd) AS changed
""")


def apply_provider_status(session, payment_id, status, reason=None):
    """Set a pending payment to 'succeeded' or 'failed'. Returns True if it changed."""
    if status not in ("succeeded", "failed"):
        raise ValueError("status must be 'succeeded' or 'failed'")
    row = session.execute(SQL, {"id": payment_id, "status": status, "reason": reason}).mappings().one()
    return row["changed"] == 1