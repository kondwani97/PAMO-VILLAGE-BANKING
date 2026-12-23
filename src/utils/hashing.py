import hashlib
from decimal import Decimal


def payload_hash(request_type, amount, recipient_user_id, recipient_account, purpose):
    """Fingerprint of a payout request. Approvals are only valid while this still matches, so any
    change to the amount, recipient or purpose forces fresh approvals. Always use this one function."""
    canonical = "|".join([
        str(request_type),
        f"{Decimal(amount):.2f}",
        str(recipient_user_id or ""),
        recipient_account or "",
        purpose or "",
    ])
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()