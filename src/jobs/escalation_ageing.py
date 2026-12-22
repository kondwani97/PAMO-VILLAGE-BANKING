"""Flag escalation cases that have been open longer than the agreed turnaround.

Open cases are those that are 'open', 'with_hr' or 'partially_recovered'. The turnaround is the
platform setting 'escalation_turnaround_days' (7 days if the setting does not exist). If any case is
past it, every active platform admin gets one summary notification. Nothing else is changed.
"""
from sqlalchemy import text

SQL = text("""
WITH cfg AS (
    SELECT COALESCE((SELECT NULLIF(value, '')::int FROM platform_settings
                      WHERE key = 'escalation_turnaround_days'), 7) AS days
),
open_cases AS (
    SELECT e.id, e.opened_at,
           floor(extract(epoch FROM (now() - e.opened_at)) / 86400)::int AS age_days
      FROM escalations e
     WHERE e.status IN ('open', 'with_hr', 'partially_recovered')
),
late AS (
    SELECT o.* FROM open_cases o CROSS JOIN cfg
     WHERE o.opened_at < now() - make_interval(days => cfg.days)
),
stats AS (
    SELECT count(*) AS late_count, COALESCE(max(age_days), 0) AS oldest FROM late
),
notified AS (
    INSERT INTO notifications (user_id, channel, title, body)
    SELECT u.id, 'in_app', 'Escalation cases past turnaround',
           s.late_count::text || ' escalation case(s) are past the ' || c.days::text
           || '-day turnaround. The oldest has been open ' || s.oldest::text || ' days.'
      FROM users u CROSS JOIN stats s CROSS JOIN cfg c
     WHERE u.is_platform_admin AND u.status = 'active' AND s.late_count > 0
    RETURNING id
)
SELECT (SELECT count(*) FROM open_cases)  AS open_cases,
       (SELECT late_count FROM stats)     AS past_turnaround,
       (SELECT oldest FROM stats)         AS oldest_days,
       (SELECT days FROM cfg)             AS turnaround_days,
       (SELECT count(*) FROM notified)    AS admins_notified
""")


def run(session):
    row = session.execute(SQL).mappings().one()
    return {k: int(v) for k, v in row.items()}