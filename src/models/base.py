"""Shared building blocks for every model. Column types mirror the PostgreSQL schema exactly:
UUID ids that the database generates, NUMERIC(14,2) money, timestamps with time zone."""
from datetime import date, datetime
from decimal import Decimal
from uuid import UUID as PyUUID

from sqlalchemy import Column, DateTime, func, text
from sqlalchemy.dialects.postgresql import UUID

from ..extensions import db


class IdMixin:
    id = Column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))


class CreatedMixin:
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())


class TimestampMixin(CreatedMixin):
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())


def _jsonable(value):
    if isinstance(value, Decimal):
        return str(value)           # money stays exact, never a float
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if isinstance(value, PyUUID):
        return str(value)
    return value


class DictMixin:
    """to_dict() for Postman and API responses. List column names in _hidden to keep them out."""
    _hidden = ()

    def to_dict(self):
        return {c.name: _jsonable(getattr(self, c.key))
                for c in self.__table__.columns if c.name not in self._hidden}

    def __repr__(self):
        return f"<{type(self).__name__} {getattr(self, 'id', None)}>"


Model = db.Model