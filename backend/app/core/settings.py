#핵심 구성 요소
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    PROJECT_NAME: str = "mosajo API"
    BACKEND_CORS_ORIGINS: list[str] = ["http://localhost:3000"]
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
)


settings = Settings()