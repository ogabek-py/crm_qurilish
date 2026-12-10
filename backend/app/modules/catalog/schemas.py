from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ComplexRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str


class ApartmentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    complex_id: int
    number: str
    rooms: int
    price_uzs: int
    availability: str


class PublicCompanyRead(BaseModel):
    """Non-sensitive company identity for the public catalogue shell."""

    slug: str
    name: str
    demo: bool


class LeadCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    full_name: str = Field(min_length=2, max_length=80)
    phone: str = Field(pattern="^\\+998\\d{9}$")
    apartment_id: int = Field(gt=0)
    consent: Literal[True]
    request_key: str | None = Field(
        default=None,
        min_length=16,
        max_length=64,
        pattern="^[A-Za-z0-9_-]+$",
    )

    @field_validator("full_name")
    @classmethod
    def normalize_name(cls, value: str) -> str:
        value = " ".join(value.split())
        if len(value) < 2:
            raise ValueError("Ism kamida ikki belgidan iborat bo‘lsin")
        return value


class LeadReceipt(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    stage: str


class ComplexInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str = Field(min_length=2, max_length=120)


class ApartmentInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    complex_id: int = Field(gt=0)
    number: str = Field(min_length=1, max_length=30)
    rooms: int = Field(ge=1, le=10)
    price_uzs: int = Field(gt=0, le=10**15)


class ApartmentPatch(BaseModel):
    model_config = ConfigDict(extra="forbid")
    number: str | None = Field(default=None, min_length=1, max_length=30)
    rooms: int | None = Field(default=None, ge=1, le=10)
