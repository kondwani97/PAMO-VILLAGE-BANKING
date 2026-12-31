from decimal import Decimal

from sqlalchemy import Column, DateTime, ForeignKey, Text, func
from sqlalchemy.dialects.postgresql import UUID

from ..extensions import db
from .base import DictMixin


class PlatformSetting(DictMixin, db.Model):
    """Settings the platform admin can change without redeploying (fee, approval expiry, ...)."""
    __tablename__ = "platform_settings"

    key = Column(Text, primary_key=True)
    value = Column(Text, nullable=False)
    updated_by = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())

    updater = db.relationship("User")

    @classmethod
    def get(cls, key, default=None):
        row = db.session.get(cls, key)
        return row.value if row is not None else default

    @classmethod
    def get_int(cls, key, default=None):
        value = cls.get(key)
        return int(value) if value not in (None, "") else default

    @classmethod
    def get_decimal(cls, key, default=None):
        value = cls.get(key)
        return Decimal(value) if value not in (None, "") else default

    @classmethod
    def set(cls, key, value, updated_by=None):
        """Create or update a setting. The caller commits."""
        row = db.session.get(cls, key)
        if row is None:
            row = cls(key=key, value=str(value), updated_by=updated_by)
            db.session.add(row)
        else:
            row.value = str(value)
            row.updated_by = updated_by
        return row