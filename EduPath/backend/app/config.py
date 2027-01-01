from functools import lru_cache
from typing import Annotated, List

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


class Settings(BaseSettings):
    app_env: str = "development"
    secret_key: SecretStr = SecretStr("dev-only-change-this-secret-before-deploying")
    access_token_expire_minutes: int = Field(default=60, ge=1, le=1440)
    mongodb_uri: str = ""
    mongodb_database: str = "edupath"
    frontend_origins: Annotated[List[str], NoDecode] = Field(default_factory=lambda: ["http://localhost:5173"])
    llm_provider: str = "openai-compatible"
    llm_api_key: SecretStr = SecretStr("")
    llm_base_url: str = "https://api.openai.com/v1"
    llm_model: str = "gpt-4o-mini"
    llm_timeout_seconds: float = Field(default=20, ge=1, le=120)

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    @field_validator("frontend_origins", mode="before")
    @classmethod
    def parse_origins(cls, value):
        if isinstance(value, str):
            return [item.strip() for item in value.split(",") if item.strip()]
        return value

    @field_validator("secret_key")
    @classmethod
    def require_production_secret(cls, value, info):
        env = info.data.get("app_env", "development")
        if env == "production" and len(value.get_secret_value()) < 32:
            raise ValueError("SECRET_KEY must be at least 32 characters in production")
        return value


@lru_cache()
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
