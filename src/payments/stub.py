"""A fake provider for development and tests, used until a real aggregator is chosen.

How it behaves is decided by the provider reference text, so you can steer it from test data:
    ...FAIL...      get_status says the payment failed
    ...PENDING...   get_status says it is still pending
    ...ERROR...     get_status raises ProviderError (provider unreachable)
    anything else   the payment succeeded
For the daily statement it echoes our own succeeded payments with a 'STUB-' reference, except:
    ...MISSING...   the provider has no record of it
    ...-AMT450      the provider recorded 450 instead of our amount
"""
import hashlib
import hmac
import re
import uuid
from decimal import Decimal

from flask import current_app
from sqlalchemy import text

from ..extensions import db
from .base import PaymentProvider, ProviderError, ProviderStatus, StatementLine


class StubProvider(PaymentProvider):
    def create_wallet(self, group_id):
        return {"provider": "stub", "provider_ref": f"STUB-WALLET-{group_id}"}

    def request_collection(self, payer, amount, reference):
        return f"STUB-OK-{uuid.uuid4()}"

    def create_payout(self, wallet_ref, recipient_account, amount, idempotency_key):
        return f"STUB-OK-{idempotency_key}"

    def get_status(self, provider_ref):
        ref = (provider_ref or "").upper()
        if "ERROR" in ref:
            raise ProviderError(f"stub provider unreachable for {provider_ref}")
        if "FAIL" in ref:
            return ProviderStatus("failed", "Declined by the (stub) provider")
        if "PENDING" in ref:
            return ProviderStatus("pending")
        return ProviderStatus("succeeded")

    def verify_webhook(self, headers, body):
        secret = (current_app.config.get("PAYMENT_WEBHOOK_SECRET") or "").encode()
        sent = headers.get("X-Signature", "")
        good = hmac.new(secret, body, hashlib.sha256).hexdigest()
        return bool(secret) and hmac.compare_digest(sent, good)

    def get_statement(self, day):
        rows = db.session.execute(text("""
            SELECT provider_ref, direction, amount FROM payments
             WHERE provider_ref LIKE 'STUB-%' AND provider_ref NOT LIKE '%MISSING%'
               AND status = 'succeeded'
               AND (updated_at AT TIME ZONE 'Africa/Lusaka')::date = :d
        """), {"d": day}).all()
        lines = []
        for ref, direction, amount in rows:
            m = re.search(r"-AMT(\d+(?:\.\d+)?)$", ref)
            lines.append(StatementLine(ref, direction, Decimal(m.group(1)) if m else amount))
        return lines