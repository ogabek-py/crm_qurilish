from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, SecretStr


class UserCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    username: str = Field(pattern="^[a-z0-9_.-]{3,80}$")
    password: SecretStr = Field(min_length=12, max_length=128)
    role: Literal["seller", "viewer"]
