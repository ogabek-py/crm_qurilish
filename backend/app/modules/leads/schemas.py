from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.modules.catalog.schemas import LeadReceipt


class LeadRead(LeadReceipt):
    """One lead plus the safe, company-scoped apartment context sales needs."""

    full_name: str
    phone: str
    apartment_id: int
    version: int
    source: str = "web"
    consent_at: datetime
    apartment_number: str | None = None
    rooms: int | None = None
    price_uzs: int | None = None
    availability: str | None = None
    complex_name: str | None = None


class StageChange(BaseModel):
    model_config = ConfigDict(extra="forbid")
    stage: Literal["new", "contacted", "viewing", "won", "lost"]
    expected_version: int = Field(ge=1)


class LeadNoteCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    kind: Literal["note", "call", "meeting"] = "note"
    body: str = Field(min_length=1, max_length=2000)


class LeadNoteRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    lead_id: int
    author_id: int
    author_username: str | None = None
    kind: str
    body: str
    created_at: datetime


class DashboardStage(BaseModel):
    stage: Literal["new", "contacted", "viewing", "won", "lost"]
    count: int


class DashboardDay(BaseModel):
    date: str
    count: int


class DashboardStock(BaseModel):
    available: int
    reserved: int
    sold: int
    total: int


class DashboardRead(BaseModel):
    period_days: int
    from_date: datetime
    to_date: datetime
    generated_at: datetime
    leads_total: int
    leads_open: int
    leads_won: int
    leads_lost: int
    conversion_percent: float
    stages: list[DashboardStage]
    daily: list[DashboardDay]
    apartments: DashboardStock
    complexes: int
