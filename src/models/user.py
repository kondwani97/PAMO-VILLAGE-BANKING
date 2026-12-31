from datetime import datetime, timedelta, timezone

from flask_login import UserMixin
from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from werkzeug.security import check_password_hash, generate_password_hash

from ..extensions import db
from .base import DictMixin, IdMixin, TimestampMixin


class User(UserMixin, IdMixin, TimestampMixin, DictMixin, db.Model):
    """An employee, or a platform admin (company_id is empty and is_platform_admin is true)."""
    __tablename__ = "users"
    __table_args__ = (UniqueConstraint("company_id", "employee_id"),)
    _hidden = ("password_hash",)

    STATUSES = ("invited", "pending_verification", "active", "suspended", "left_company")

    company_id = Column(UUID(as_uuid=True), ForeignKey("companies.id"))
    full_name = Column(Text, nullable=False)
    phone = Column(Text, nullable=False, unique=True)
    email = Column(Text, unique=True)
    national_id = Column(Text)          # NRC. To be encrypted at application level (FIELD_ENCRYPTION_KEY)
    employee_id = Column(Text)
    password_hash = Column(Text, nullable=False)
    is_platform_admin = Column(Boolean, nullable=False, server_default="false")
    payout_account = Column(Text)       # mobile money or bank reference; payouts only go here
    payout_account_changed_at = Column(DateTime(timezone=True))
    status = Column(Text, nullable=False, server_default="invited")

    company = db.relationship("Company", backref="users")

    # --- login ---
    def set_password(self, raw_password: str) -> None:
        self.password_hash = generate_password_hash(raw_password)

    def check_password(self, raw_password: str) -> bool:
        return check_password_hash(self.password_hash, raw_password)

    @property
    def is_active(self) -> bool:        # used by Flask-Login: suspended users cannot log in
        return self.status == "active"

    # --- payout account ---
    def set_payout_account(self, account: str) -> None:
        """Changing the account restarts the waiting period before it can be used for payouts."""
        self.payout_account = account.strip()
        self.payout_account_changed_at = datetime.now(timezone.utc)

    def payout_account_usable(self, wait_hours: int) -> bool:
        if not (self.payout_account or "").strip():
            return False
        if self.payout_account_changed_at is None:
            return True
        return datetime.now(timezone.utc) - self.payout_account_changed_at >= timedelta(hours=wait_hours)