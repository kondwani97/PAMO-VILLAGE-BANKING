from flask import current_app

from .base import PaymentProvider, ProviderError, ProviderStatus, StatementLine
from .stub import StubProvider


def get_provider(name=None) -> PaymentProvider:
    """Return the provider chosen by PAYMENT_PROVIDER in the config."""
    name = (name or current_app.config["PAYMENT_PROVIDER"]).lower()
    if name == "stub":
        return StubProvider()
    raise ProviderError(f"Payment provider '{name}' is not set up yet")


__all__ = ["get_provider", "PaymentProvider", "ProviderError", "ProviderStatus", "StatementLine"]