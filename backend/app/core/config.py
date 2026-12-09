from functools import lru_cache

from pydantic import SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: SecretStr
    cors_origins: list[str] = []
    allowed_hosts: list[str] = ["localhost", "127.0.0.1", "testserver"]
    environment: str = "development"
    jwt_secret: SecretStr
    access_minutes: int = 15
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @field_validator("database_url", mode="before")
    @classmethod
    def normalize_database_url(cls, value):
        if isinstance(value, SecretStr):
            value = value.get_secret_value()
        if isinstance(value, str):
            for prefix in ("postgres://", "postgresql://"):
                if value.startswith(prefix):
                    return "postgresql+psycopg://" + value[len(prefix):]
        return value

    @model_validator(mode="after")
    def validate_settings(self):
        if not self.database_url.get_secret_value().startswith("postgresql+psycopg://"):
            raise ValueError("Use PostgreSQL with psycopg")
        if len(self.jwt_secret.get_secret_value()) < 40:
            raise ValueError("JWT_SECRET needs at least 40 random characters")
        if self.jwt_secret.get_secret_value().startswith("REPLACE"):
            raise ValueError("Generate a real random JWT_SECRET")
        if not self.allowed_hosts or "*" in self.allowed_hosts:
            raise ValueError("List explicit ALLOWED_HOSTS")
        if self.environment == "production" and any(
            not s.startswith("https://") for s in self.cors_origins
        ):
            raise ValueError("Production needs explicit HTTPS origins")
        return self


@lru_cache
def settings():
    return Settings()
