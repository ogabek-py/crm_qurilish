from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.modules.catalog.schemas import LeadReceipt


class LeadRead(LeadReceipt):
    full_name: str
    phone: str
    apartment_id: int
    version: int


class StageChange(BaseModel):
    model_config = ConfigDict(extra="forbid")
    stage: Literal["new", "contacted", "viewing", "won", "lost"]
    expected_version: int = Field(ge=1)
