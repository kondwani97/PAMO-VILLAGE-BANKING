"""Remind members about money that is due in the next 3 days (in-app notifications).

1. Loan instalments still 'due' on active loans: the borrower is reminded
   (for a group-to-group loan, the borrowing group's President and Secretary).
2. Monthly contributions: members who have not yet paid this month's contribution are reminded in
   the 3 days up to and including the group's contribution day. Contribution months are counted in
   calendar months from the group's start date.
The same reminder is never sent twice to the same person within 20 hours, so re-running is safe.
SMS and email reminders will be added on top of this later.
"""
from sqlalchemy import text

SQL = text("""
WITH today AS (
    SELECT (now() AT TIME ZONE 'Africa/Lusaka')::date AS d
),
inst AS (
    SELECT li.due_date, l.borrower_id, l.borrower_group_id,
           (li.principal_due - li.principal_paid + li.interest_due - li.interest_paid) AS outstanding
      FROM loan_installments li
      JOIN loans l ON l.id = li.loan_id
      CROSS JOIN today t
     WHERE li.status = 'due' AND l.status = 'active'
       AND li.due_date BETWEEN t.d AND t.d + 3
),
grp AS (
    SELECT g.id, g.name, g.min_saving,
           (date_trunc('month', t.d)::date
              + (LEAST(g.contribution_day,
                       extract(day FROM (date_trunc('month', t.d) + interval '1 month - 1 day'))::int) - 1)
           ) AS due_date,
           ((extract(year FROM age(t.d, g.start_date)) * 12
             + extract(month FROM age(t.d, g.start_date)))::int + 1) AS cycle_month
      FROM groups g
      CROSS JOIN today t
     WHERE g.status = 'active' AND g.contribution_day IS NOT NULL AND g.start_date IS NOT NULL
       AND t.d BETWEEN g.start_date AND COALESCE(g.end_date, t.d)
),
reminders AS (
    SELECT gm.user_id, 'Loan instalment due soon' AS title,
           'Your loan instalment of K' || i.outstanding::text || ' is due on '
           || to_char(i.due_date, 'DD Mon YYYY') || '. Pay in the app to stay on track.' AS body
      FROM inst i
      JOIN group_members gm ON gm.id = i.borrower_id
    UNION ALL
    SELECT gm.user_id, 'Loan instalment due soon',
           'Your group has a loan instalment of K' || i.outstanding::text || ' due on '
           || to_char(i.due_date, 'DD Mon YYYY') || '.'
      FROM inst i
      JOIN group_members gm ON gm.group_id = i.borrower_group_id
                           AND gm.role IN ('president', 'secretary') AND gm.status = 'active'
    UNION ALL
    SELECT gm.user_id, 'Contribution due soon',
           'Your monthly contribution for ' || g.name || ' (minimum K' || g.min_saving::text
           || ') is due on ' || to_char(g.due_date, 'DD Mon YYYY') || '.'
      FROM grp g
      JOIN group_members gm ON gm.group_id = g.id AND gm.status = 'active'
      CROSS JOIN today t
     WHERE t.d BETWEEN g.due_date - 3 AND g.due_date
       AND NOT EXISTS (SELECT 1 FROM contributions c
                        WHERE c.group_id = g.id AND c.member_id = gm.id
                          AND c.cycle_month = g.cycle_month)
),
sent AS (
    INSERT INTO notifications (user_id, channel, title, body)
    SELECT r.user_id, 'in_app', r.title, r.body
      FROM (SELECT DISTINCT user_id, title, body FROM reminders) r
     WHERE NOT EXISTS (SELECT 1 FROM notifications n
                        WHERE n.user_id = r.user_id AND n.body = r.body
                          AND n.created_at > now() - interval '20 hours')
    RETURNING title
)
SELECT count(*)                                                   AS reminders_sent,
       count(*) FILTER (WHERE title = 'Loan instalment due soon') AS instalment_reminders,
       count(*) FILTER (WHERE title = 'Contribution due soon')    AS contribution_reminders
  FROM sent
""")


def run(session):
    row = session.execute(SQL).mappings().one()
    return {k: int(v) for k, v in row.items()}