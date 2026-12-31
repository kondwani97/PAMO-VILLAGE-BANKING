from sqlalchemy import Column, Text

from ..extensions import db
from .base import DictMixin, IdMixin, TimestampMixin


class Company(IdMixin, TimestampMixin, DictMixin, db.Model):
    """A partner company. Everything with its HR department is handled offline; HR never logs in."""
    __tablename__ = "companies"

    AGREEMENT_STATUSES = ("in_discussion", "signed", "suspended")

    name = Column(Text, nullable=False, unique=True)
    agreement_status = Column(Text, nullable=False, server_default="in_discussion")
    agreement_ref = Column(Text)        # where the signed document is kept (offline)
    hr_contact = Column(Text)           # offline HR contact details
    escalation_notes = Column(Text)     # the agreed escalation procedure and turnaround

    @property
    def can_onboard_employees(self) -> bool:
        """Only companies with a signed agreement may have employees register."""
        return self.agreement_status == "signed"