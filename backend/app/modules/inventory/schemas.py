from pydantic import BaseModel, ConfigDict, Field


class ComplexInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str = Field(min_length=2, max_length=120)


class ApartmentInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    complex_id: int = Field(gt=0)
    number: str = Field(min_length=1, max_length=30)
    rooms: int = Field(ge=1, le=10)
    price_uzs: int = Field(gt=0, le=10**15)


class PriceChange(BaseModel):
    model_config = ConfigDict(extra="forbid")
    price_uzs: int = Field(gt=0, le=10**15)
    expected_price_uzs: int = Field(gt=0)
