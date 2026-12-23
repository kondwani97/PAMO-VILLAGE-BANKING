"""Close-out of groups whose cycle has ended (end_date is before today, Zambia time).

Part 1 - start close-out. For each ended, still-active group:
  * it is skipped (and the President and Secretary are told, once a week) if
      - a loan is still unsettled (requested, approved, disbursing, active, overdue, escalated), or
      - a member who left still has savings in the group, or
      - an active member with savings has no payout account;
  * otherwise one 'cycle_payout' approval request is created per member with savings:
        payout = savings + share of distributable interest   (the Secretary also gets the admin fee)
        distributable interest = interest received - platform fee - Secretary fee
        share = distributable interest x member savings / total savings, rounded to the ngwee, with any
                leftover ngwee going to the biggest saver so the totals match exactly
        Secretary fee = group.secretary_fee_pct x interest received
  * members who already have an open or completed payout request are not given another.
  Every request still needs the President and the Secretary to approve it (approval engine).

Part 2 - finish. A group is set to 'closed' once every member with savings has a completed payout and
nothing is left unsettled.

Still to come: check the pool has enough money for all payouts (needs the ledger service), and a rule
for sharing losses when a loan is written off.
"""
import logging
from decimal import Decimal, ROUND_HALF_UP

from sqlalchemy import text

from ..utils.hashing import payload_hash

log = logging.getLogger(__name__)
CENT = Decimal("0.01")

ENDED_GROUPS = text("""
    SELECT g.id, g.name, g.secretary_fee_pct
      FROM groups g
     WHERE g.status = 'active' AND g.end_date IS NOT NULL
       AND g.end_date < (now() AT TIME ZONE 'Africa/Lusaka')::date
     ORDER BY g.end_date, g.id
""")
UNSETTLED_LOANS = text("""
    SELECT count(*) FROM loans
     WHERE group_id = :g AND status IN
           ('requested','pending_approval','approved','disbursing','active','overdue','escalated')
""")
INACTIVE_SAVINGS = text("""
    SELECT count(DISTINCT gm.id) FROM group_members gm JOIN contributions c ON c.member_id = gm.id
     WHERE gm.group_id = :g AND gm.status <> 'active'
""")
MEMBERS = text("""
    SELECT gm.id AS member_id, gm.user_id, gm.role, u.full_name, u.payout_account,
           COALESCE(SUM(c.amount), 0) AS savings
      FROM group_members gm
      JOIN users u ON u.id = gm.user_id
      LEFT JOIN contributions c ON c.member_id = gm.id AND c.group_id = gm.group_id
     WHERE gm.group_id = :g AND gm.status = 'active'
     GROUP BY gm.id, gm.user_id, gm.role, u.full_name, u.payout_account
    HAVING COALESCE(SUM(c.amount), 0) > 0
     ORDER BY COALESCE(SUM(c.amount), 0) DESC, gm.id
""")
INTEREST = text("""
    SELECT COALESCE(SUM(r.interest_part), 0) FROM repayments r JOIN loans l ON l.id = r.loan_id WHERE l.group_id = :g
""")
PLATFORM_FEE = text("SELECT COALESCE(SUM(fee_amount), 0) FROM fee_records WHERE group_id = :g")
EXPIRY_HOURS = text("SELECT COALESCE((SELECT NULLIF(value, '')::int FROM platform_settings WHERE key = 'approval_expiry_hours'), 72)")
HAS_REQUEST = text("""
    SELECT 1 FROM approval_requests
     WHERE group_id = :g AND type = 'cycle_payout' AND recipient_user_id = :u
       AND status IN ('pending','partially_approved','approved','executing','completed','rejected')
""")
INSERT_REQUEST = text("""
    INSERT INTO approval_requests (group_id, type, amount, recipient_user_id, recipient_account, purpose,
                                   payload_hash, status, requested_by, expires_at)
    VALUES (:g, 'cycle_payout', :amount, :u, :account, :purpose, :hash, 'pending', NULL,
            now() + make_interval(hours => :hours))
    RETURNING id
""")
AUDIT = text("""
    INSERT INTO audit_log (action, entity, entity_id, after)
    VALUES (:action, 'approval_request', :id, CAST(:after AS jsonb))
""")
OFFICERS = text("""
    SELECT user_id FROM group_members
     WHERE group_id = :g AND role IN ('president', 'secretary') AND status = 'active'
""")
NOTIFY = text("""
    INSERT INTO notifications (user_id, channel, title, body)
    SELECT :u, 'in_app', :title, :body
     WHERE NOT EXISTS (SELECT 1 FROM notifications n WHERE n.user_id = :u AND n.body = :body
                          AND n.created_at > now() - make_interval(days => :days))
""")
CLOSE_GROUPS = text("""
WITH closable AS (
    SELECT g.id, g.name FROM groups g
     WHERE g.status = 'active' AND g.end_date IS NOT NULL
       AND g.end_date < (now() AT TIME ZONE 'Africa/Lusaka')::date
       AND EXISTS (SELECT 1 FROM approval_requests a
                    WHERE a.group_id = g.id AND a.type = 'cycle_payout' AND a.status = 'completed')
       AND NOT EXISTS (SELECT 1 FROM approval_requests a
                        WHERE a.group_id = g.id AND a.type = 'cycle_payout'
                          AND a.status IN ('pending','partially_approved','approved','executing'))
       AND NOT EXISTS (SELECT 1 FROM loans l WHERE l.group_id = g.id AND l.status IN
                       ('requested','pending_approval','approved','disbursing','active','overdue','escalated'))
       AND NOT EXISTS (SELECT 1 FROM group_members gm
                        WHERE gm.group_id = g.id
                          AND EXISTS (SELECT 1 FROM contributions c WHERE c.member_id = gm.id)
                          AND NOT EXISTS (SELECT 1 FROM approval_requests a
                                           WHERE a.group_id = g.id AND a.type = 'cycle_payout'
                                             AND a.recipient_user_id = gm.user_id AND a.status = 'completed'))
),
closed AS (
    UPDATE groups SET status = 'closed', updated_at = now()
     WHERE id IN (SELECT id FROM closable) RETURNING id, name
),
note AS (
    INSERT INTO notifications (user_id, channel, title, body)
    SELECT gm.user_id, 'in_app', 'Cycle closed',
           'The cycle for ' || c.name || ' is closed. All payouts are complete.'
      FROM closed c JOIN group_members gm ON gm.group_id = c.id AND gm.status = 'active'
    RETURNING id
),
aud AS (
    INSERT INTO audit_log (action, entity, entity_id, after)
    SELECT 'group.closed', 'group', c.id::text, jsonb_build_object('status', 'closed') FROM closed c
    RETURNING id
)
SELECT (SELECT count(*) FROM closed) AS closed
""")


def _money(value) -> Decimal:
    return Decimal(value).quantize(CENT, rounding=ROUND_HALF_UP)


def _tell_officers(session, group_id, title, body, days):
    for (user_id,) in session.execute(OFFICERS, {"g": group_id}).all():
        session.execute(NOTIFY, {"u": user_id, "title": title, "body": body, "days": days})


def build_plan(members, interest, platform_fee, secretary_fee_pct):
    """Return (rows, distributable). Each row: member dict + interest_share, fee, total (Decimals)."""
    secretary_fee = _money(interest * Decimal(secretary_fee_pct))
    distributable = max(_money(interest - platform_fee - secretary_fee), Decimal("0"))
    total_savings = sum((Decimal(m["savings"]) for m in members), Decimal("0"))
    shares = [_money(distributable * Decimal(m["savings"]) / total_savings) for m in members]
    if shares:  # leftover ngwee go to the biggest saver (members are sorted biggest first)
        shares[0] += distributable - sum(shares)
    rows = []
    for m, share in zip(members, shares):
        fee = secretary_fee if m["role"] == "secretary" else Decimal("0")
        rows.append({**m, "savings": _money(m["savings"]), "interest_share": share, "fee": fee,
                     "total": _money(m["savings"]) + share + fee})
    return rows, distributable


def run(session):
    summary = {"groups_ended": 0, "groups_started": 0, "payout_requests_created": 0,
               "total_payout_amount": Decimal("0"), "blocked_by_loans": 0,
               "blocked_inactive_member_savings": 0, "blocked_missing_payout_account": 0}
    hours = session.execute(EXPIRY_HOURS).scalar()

    for group in session.execute(ENDED_GROUPS).mappings().all():
        summary["groups_ended"] += 1
        g, name = group["id"], group["name"]

        if session.execute(UNSETTLED_LOANS, {"g": g}).scalar():
            summary["blocked_by_loans"] += 1
            _tell_officers(session, g, "Cycle close-out waiting",
                           f"The cycle for {name} has ended but some loans are not settled yet. "
                           "Payouts will start once every loan is repaid, recovered or written off.", 7)
            continue
        if session.execute(INACTIVE_SAVINGS, {"g": g}).scalar():
            summary["blocked_inactive_member_savings"] += 1
            _tell_officers(session, g, "Cycle close-out waiting",
                           f"The cycle for {name} has ended but a member who left still has savings in "
                           "the group. Contact the platform team to sort this out.", 7)
            continue

        members = [dict(m) for m in session.execute(MEMBERS, {"g": g}).mappings().all()]
        missing = [m["full_name"] for m in members if not (m["payout_account"] or "").strip()]
        if missing:
            summary["blocked_missing_payout_account"] += 1
            _tell_officers(session, g, "Cycle close-out waiting",
                           f"The cycle for {name} has ended. These members need a payout account before "
                           f"payouts can start: {', '.join(missing)}.", 7)
            continue
        if not members:
            continue

        interest = Decimal(session.execute(INTEREST, {"g": g}).scalar())
        platform_fee = Decimal(session.execute(PLATFORM_FEE, {"g": g}).scalar())
        rows, _ = build_plan(members, interest, platform_fee, group["secretary_fee_pct"])

        created = 0
        for r in rows:
            if session.execute(HAS_REQUEST, {"g": g, "u": r["user_id"]}).first():
                continue
            purpose = f"Cycle close-out payout: savings K{r['savings']} + interest K{r['interest_share'] + r['fee']}"
            request_id = session.execute(INSERT_REQUEST, {
                "g": g, "amount": r["total"], "u": r["user_id"], "account": r["payout_account"].strip(),
                "purpose": purpose,
                "hash": payload_hash("cycle_payout", r["total"], r["user_id"], r["payout_account"].strip(), purpose),
                "hours": hours}).scalar()
            session.execute(AUDIT, {"action": "cycle_payout.requested", "id": str(request_id),
                                    "after": f'{{"amount": "{r["total"]}", "group": "{name}"}}'})
            session.execute(NOTIFY, {"u": r["user_id"], "title": "Cycle payout requested", "days": 1,
                                     "body": f"The cycle for {name} has ended. Your payout of K{r['total']} "
                                             f"(savings K{r['savings']} + interest K{r['interest_share'] + r['fee']}) "
                                             "has been sent for approval."})
            created += 1
            summary["total_payout_amount"] += r["total"]
        if created:
            summary["groups_started"] += 1
            summary["payout_requests_created"] += created
            _tell_officers(session, g, "Cycle payouts waiting for approval",
                           f"{created} payout request(s) for {name} are waiting for your approval.", 1)

    summary["groups_closed"] = session.execute(CLOSE_GROUPS).scalar()
    summary["total_payout_amount"] = str(summary["total_payout_amount"])
    return summary