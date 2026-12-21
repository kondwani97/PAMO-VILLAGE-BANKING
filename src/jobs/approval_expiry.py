"""Expire payout requests that were not fully approved before expires_at.

For every expired request: the request becomes 'expired', any loan waiting on it becomes 'expired',
every active member of the group gets an in-app notification, and an audit row is written.
Running it again straight away finds nothing new, so it is safe to run as often as you like.
"""
from sqlalchemy import text

SQL = text("""
WITH expired AS (
    UPDATE approval_requests
       SET status = 'expired', updated_at = now()
     WHERE status IN ('pending', 'partially_approved')
       AND expires_at < now()
    RETURNING id, group_id, type, amount
),
loans_expired AS (
    UPDATE loans
       SET status = 'expired', updated_at = now()
     WHERE approval_request_id IN (SELECT id FROM expired)
       AND status IN ('requested', 'pending_approval', 'approved')
    RETURNING id
),
notified AS (
    INSERT INTO notifications (user_id, channel, title, body)
    SELECT gm.user_id, 'in_app', 'Payout request expired',
           'A ' || replace(e.type, '_', ' ') || ' request of K' || e.amount::text
           || ' expired before it was fully approved.'
      FROM expired e
      JOIN group_members gm ON gm.group_id = e.group_id AND gm.status = 'active'
    RETURNING id
),
audited AS (
    INSERT INTO audit_log (action, entity, entity_id, after)
    SELECT 'approval_request.expired', 'approval_request', e.id::text,
           jsonb_build_object('status', 'expired', 'group_id', e.group_id, 'amount', e.amount)
      FROM expired e
    RETURNING id
)
SELECT (SELECT count(*) FROM expired)       AS requests_expired,
       (SELECT count(*) FROM loans_expired) AS loans_expired,
       (SELECT count(*) FROM notified)      AS notifications_sent,
       (SELECT count(*) FROM audited)       AS audit_rows
""")


def run(session):
    row = session.execute(SQL).mappings().one()
    return {k: int(v) for k, v in row.items()}