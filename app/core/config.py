from functools import lru_cache
from typing import Annotated

from pydantic import Field, HttpUrl
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime configuration for the Secure AI Gateway."""

    model_config = SettingsConfigDict(env_file=".env", env_prefix="GATEWAY_")

    app_name: str = "Secure AI Gateway"
    jwt_secret: str = Field(default="dev-only-change-me", min_length=16)
    jwt_algorithm: str = "HS256"
    access_token_minutes: int = 30
    refresh_token_minutes: int = 60 * 24 * 7
    request_limit: int = 60
    request_window_seconds: int = 60
    inference_backend_url: Annotated[HttpUrl | None, Field(description="Triton/NIM-compatible backend URL")] = None
    allow_mock_inference: bool = True


@lru_cache
def get_settings() -> Settings:
    return Settings()
