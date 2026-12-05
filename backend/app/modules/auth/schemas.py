from pydantic import BaseModel, Field, SecretStr


class RefreshRequest(BaseModel):
    refresh_token: SecretStr = Field(min_length=1, max_length=4096)
