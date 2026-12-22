"""Mark unpaid instalments and their loans as overdue.

- An instalment still 'due' whose due date (Zambia time) has passed becomes 'overdue'.
- An 'active' loan with a newly overdue instalment becomes 'overdue'.
- An 'overdue' loan with no overdue instalments left goes back to 'active'.
- The borrower (or the borrowing group's officers) and the lending group's President and Secretary
  are notified once, when the instalment first becomes overdue, and an audit row is written.
Running it again straight away finds nothing new.
"""
from sqlalchemy import text

SQL = text("""
WITH today AS (
    SELECT (now() AT TIME ZONE 'Africa/Lusaka')::date AS d
),
newly AS (
    UPDATE loan_installments li
       SET status = 'overdue'
      FROM loans l, today t
     WHERE li.loan_id = l.id
       AND li.status = 'due'
       AND li.due_date < t.d
       AND l.status IN ('active', 'overdue')
    RETURNING li.id, li.loan_id, li.due_date,
              (li.principal_due - li.principal_paid + li.interest_due - li.interest_paid) AS outstanding
),
flagged AS (
    UPDATE loans
       SET status = 'overdue', updated_at = now()
     WHERE status = 'active' AND id IN (SELECT loan_id FROM newly)
    RETURNING id
),
restored AS (
    UPDATE loans l
       SET status = 'active', updated_at = now()
     WHERE l.status = 'overdue'
       AND l.id NOT IN (SELECT loan_id FROM newly)
       AND NOT EXISTS (SELECT 1 FROM loan_installments x
                        WHERE x.loan_id = l.id AND x.status = 'overdue')
    RETURNING l.id
),
notified AS (
    INSERT INTO notifications (user_id, channel, title, body)
    SELECT gm.user_id, 'in_app', 'Loan instalment overdue',
           'Your instalment of K' || n.outstanding::text || ' was due on '
           || to_char(n.due_date, 'DD Mon YYYY')
           || ' and is now overdue. Please pay in the app to avoid escalation.'
      FROM newly n
      JOIN loans l ON l.id = n.loan_id
      JOIN group_members gm ON gm.id = l.borrower_id
    UNION ALL
    SELECT gm.user_id, 'in_app', 'Group loan overdue',
           'Your group has a loan instalment of K' || n.outstanding::text || ' due on '
           || to_char(n.due_date, 'DD Mon YYYY') || ' that is now overdue.'
      FROM newly n
      JOIN loans l ON l.id = n.loan_id
      JOIN group_members gm ON gm.group_id = l.borrower_group_id
                           AND gm.role IN ('president', 'secretary') AND gm.status = 'active'
    UNION ALL
    SELECT gm.user_id, 'in_app', 'Loan overdue',
           'A loan instalment of K' || n.outstanding::text || ' due on '
           || to_char(n.due_date, 'DD Mon YYYY')
           || ' is overdue. As an officer you can escalate it if it stays unpaid.'
      FROM newly n
      JOIN loans l ON l.id = n.loan_id
      JOIN group_members gm ON gm.group_id = l.group_id
                           AND gm.role IN ('president', 'secretary') AND gm.status = 'active'
    RETURNING id
),
audited AS (
    INSERT INTO audit_log (action, entity, entity_id, after)
    SELECT 'installment.overdue', 'loan_installment', n.id::text,
           jsonb_build_object('loan_id', n.loan_id, 'due_date', n.due_date, 'outstanding', n.outstanding)
      FROM newly n
    RETURNING id
)
SELECT (SELECT count(*) FROM newly)    AS installments_overdue,
       (SELECT count(*) FROM flagged)  AS loans_marked_overdue,
       (SELECT count(*) FROM restored) AS loans_restored_to_active,
       (SELECT count(*) FROM notified) AS notifications_sent,
       (SELECT count(*) FROM audited)  AS audit_rows
""")


def run(session):
    row = session.execute(SQL).mappings().one()
    return {k: int(v) for k, v in row.items()}