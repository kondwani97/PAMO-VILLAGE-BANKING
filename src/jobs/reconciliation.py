"""Compare yesterday's money (Zambia time) across three places: our payments, the ledger's POOL
account, and the payment provider's statement. The result is saved in reconciliation_runs (one row
per day, replaced if you run it again) and platform admins are notified of any mismatch.

Checks:
  missing_at_provider      our succeeded payment is not on the provider's statement
  missing_in_pamo          the statement has a payment we do not have
  amount_mismatch          same reference, different amount or direction
  payments_without_ledger  a succeeded payment has no ledger transaction
  totals                   net money per our payments, per the ledger and per the provider must agree
"""
import json
from decimal import Decimal

from sqlalchemy import text

from ..payments import get_provider, ProviderError

DAY = text("SELECT (now() AT TIME ZONE 'Africa/Lusaka')::date - 1")
OUR_PAYMENTS = text("""
    SELECT id, provider_ref, direction, amount FROM payments
     WHERE status = 'succeeded' AND provider_ref IS NOT NULL
       AND (updated_at AT TIME ZONE 'Africa/Lusaka')::date = :d
""")
NO_LEDGER = text("""
    SELECT p.provider_ref FROM payments p
     WHERE p.status = 'succeeded' AND p.provider_ref IS NOT NULL
       AND (p.updated_at AT TIME ZONE 'Africa/Lusaka')::date = :d
       AND NOT EXISTS (SELECT 1 FROM ledger_transactions t WHERE t.payment_id = p.id)
""")
LEDGER_TOTAL = text("""
    SELECT COALESCE(SUM(le.debit - le.credit), 0)
      FROM ledger_entries le JOIN ledger_accounts la ON la.id = le.account_id
     WHERE la.code = 'POOL' AND (le.created_at AT TIME ZONE 'Africa/Lusaka')::date = :d
""")
SAVE = text("""
    INSERT INTO reconciliation_runs (run_date, ledger_total, provider_total, status, details)
    VALUES (:d, :ledger, :provider, :status, CAST(:details AS jsonb))
    ON CONFLICT (run_date) DO UPDATE
       SET ledger_total = EXCLUDED.ledger_total, provider_total = EXCLUDED.provider_total,
           status = EXCLUDED.status, details = EXCLUDED.details, created_at = now()
""")
NOTIFY_ADMINS = text("""
    INSERT INTO notifications (user_id, channel, title, body)
    SELECT u.id, 'in_app', 'Reconciliation ' || :status, :body
      FROM users u WHERE u.is_platform_admin AND u.status = 'active'
""")


def _signed(direction, amount):
    return amount if direction == "in" else -amount


def run(session):
    day = session.execute(DAY).scalar()
    ours = {r["provider_ref"]: r for r in session.execute(OUR_PAYMENTS, {"d": day}).mappings()}

    try:
        statement = {l.provider_ref: l for l in get_provider().get_statement(day) if l.status == "succeeded"}
    except ProviderError as exc:
        session.execute(SAVE, {"d": day, "ledger": None, "provider": None, "status": "error",
                               "details": json.dumps({"error": str(exc)})})
        session.execute(NOTIFY_ADMINS, {"status": "error", "body": f"Reconciliation for {day} could not run: {exc}"})
        return {"reconciliation_date": str(day), "outcome": "error", "error": str(exc)}

    missing_at_provider = sorted(set(ours) - set(statement))
    missing_in_pamo = sorted(set(statement) - set(ours))
    amount_mismatch = [
        {"ref": ref, "ours": f"{ours[ref]['amount']:.2f}", "provider": f"{statement[ref].amount:.2f}"}
        for ref in sorted(set(ours) & set(statement))
        if ours[ref]["amount"] != statement[ref].amount or ours[ref]["direction"] != statement[ref].direction
    ]
    without_ledger = sorted(r[0] for r in session.execute(NO_LEDGER, {"d": day}))

    payments_total = sum((_signed(r["direction"], r["amount"]) for r in ours.values()), Decimal("0"))
    provider_total = sum((_signed(l.direction, l.amount) for l in statement.values()), Decimal("0"))
    ledger_total = Decimal(session.execute(LEDGER_TOTAL, {"d": day}).scalar())

    issues = len(missing_at_provider) + len(missing_in_pamo) + len(amount_mismatch) + len(without_ledger)
    totals_match = payments_total == provider_total == ledger_total
    outcome = "matched" if issues == 0 and totals_match else "mismatch"

    details = {
        "date": str(day), "payments_checked": len(ours), "statement_lines": len(statement),
        "totals": {"payments": str(payments_total), "provider": str(provider_total), "ledger": str(ledger_total)},
        "missing_at_provider": missing_at_provider, "missing_in_pamo": missing_in_pamo,
        "amount_mismatch": amount_mismatch, "payments_without_ledger": without_ledger,
    }
    session.execute(SAVE, {"d": day, "ledger": ledger_total, "provider": provider_total,
                           "status": outcome, "details": json.dumps(details)})
    if outcome == "mismatch":
        session.execute(NOTIFY_ADMINS, {
            "status": "mismatch",
            "body": f"Reconciliation for {day} found {issues} problem(s) and totals "
                    f"{'agree' if totals_match else 'differ'}. See reconciliation_runs for details."})

    return {
        "reconciliation_date": str(day), "outcome": outcome, "payments_checked": len(ours),
        "problems_found": issues, "payments_total": str(payments_total),
        "provider_total": str(provider_total), "ledger_total": str(ledger_total),
    }