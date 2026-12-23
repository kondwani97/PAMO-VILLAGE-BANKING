"""The contract every payment provider (aggregator) must follow.
Pamo only ever talks to a provider through these methods, so the aggregator can be chosen or
changed later without touching the business code."""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import List, Optional


class ProviderError(RuntimeError):
    """The provider could not be reached or returned something unusable. The caller may retry."""


@dataclass
class ProviderStatus:
    status: str                    # 'pending' | 'succeeded' | 'failed'
    reason: Optional[str] = None   # why it failed, if it did


@dataclass
class StatementLine:
    provider_ref: str
    direction: str                 # 'in' or 'out'
    amount: Decimal
    status: str = "succeeded"


class PaymentProvider(ABC):
    @abstractmethod
    def create_wallet(self, group_id: str) -> dict: ...

    @abstractmethod
    def request_collection(self, payer: str, amount: Decimal, reference: str) -> str: ...

    @abstractmethod
    def create_payout(self, wallet_ref: str, recipient_account: str, amount: Decimal,
                      idempotency_key: str) -> str: ...

    @abstractmethod
    def get_status(self, provider_ref: str) -> ProviderStatus: ...

    @abstractmethod
    def verify_webhook(self, headers: dict, body: bytes) -> bool: ...

    @abstractmethod
    def get_statement(self, day: date) -> List[StatementLine]: ...