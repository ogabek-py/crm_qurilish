from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    Column,
    DateTime,
    ForeignKeyConstraint,
    Text,
    UniqueConstraint,
)
from sqlmodel import Field, SQLModel

from app.core.clock import now


class Lead(SQLModel, table=True):
    __tablename__ = "leads"
    __table_args__ = (
        UniqueConstraint("company_id", "id"),
        UniqueConstraint(
            "company_id", "request_key", name="uq_leads_company_request_key"
        ),
        ForeignKeyConstraint(
            ["company_id", "apartment_id"], ["apartments.company_id", "apartments.id"]
        ),
        CheckConstraint(
            "stage IN ('new','contacted','viewing','won','lost')", name="ck_lead_stage"
        ),
    )
    id: int | None = Field(default=None, primary_key=True)
    company_id: int = Field(foreign_key="companies.id", index=True)
    apartment_id: int = Field(index=True)
    full_name: str = Field(max_length=80)
    phone: str = Field(max_length=13)
    stage: str = Field(default="new", max_length=20)
    source: str = Field(default="web", max_length=30)
    version: int = 1
    request_key: str | None = Field(default=None, max_length=64)
    consent_at: datetime = Field(
        default_factory=now, sa_column=Column(DateTime(timezone=True), nullable=False)
    )


class LeadNote(SQLModel, table=True):
    """Internal CRM note / logged contact. Never exposed to the public API."""

    __tablename__ = "lead_notes"
    __table_args__ = (
        UniqueConstraint("company_id", "id"),
        ForeignKeyConstraint(
            ["company_id", "lead_id"], ["leads.company_id", "leads.id"]
        ),
        CheckConstraint("kind IN ('note','call','meeting')", name="ck_lead_note_kind"),
    )
    id: int | None = Field(default=None, primary_key=True)
    company_id: int = Field(foreign_key="companies.id", index=True)
    lead_id: int = Field(index=True)
    author_id: int = Field(foreign_key="users.id", index=True)
    kind: str = Field(default="note", max_length=20)
    body: str = Field(sa_column=Column(Text, nullable=False))
    created_at: datetime = Field(
        default_factory=now, sa_column=Column(DateTime(timezone=True), nullable=False)
    )
