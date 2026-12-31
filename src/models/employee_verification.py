from sqlalchemy import Column, DateTime, ForeignKey, Text, func, text
from sqlalchemy.dialects.postgresql import JSONB, UUID

from ..extensions import db
from .base import DictMixin, IdMixin


class EmployeeVerification(IdMixin, DictMixin, db.Model):
    """The record that a platform admin checked an employee (done offline, no HR login)."""
    __tablename__ = "employee_verifications"

    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    verified_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)   # platform admin
    checklist = Column(JSONB, nullable=False, server_default=text("'{}'::jsonb"))
    evidence_ref = Column(Text)
    verified_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())

    user = db.relationship("User", foreign_keys=[user_id], backref="verifications")
    verifier = db.relationship("User", foreign_keys=[verified_by])