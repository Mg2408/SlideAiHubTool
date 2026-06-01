# config/settings.py

from typing import Optional, Literal
from pathlib import Path
from functools import lru_cache

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# -----------------------------------
# Base Directory (robust path handling)
# -----------------------------------
BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    # =====================================
    # Application Environment
    # =====================================
    APP_ENV: Literal["dev", "stage", "prod"] = "dev"

    # =====================================
    # OpenAI / Azure OpenAI
    # =====================================
    AZURE_OPENAI_ENDPOINT: Optional[str] = None
    AZURE_OPENAI_API_VERSION: Optional[str] = None
    AZURE_OPENAI_API_KEY: Optional[str] = None
    AZURE_OPENAI_DEPLOYMENT: Optional[str] = None
    AZURE_OPENAI_JUDGE_ENDPOINT: Optional[str] = None
    AZURE_OPENAI_JUDGE_DEPLOYMENT: Optional[str] = None

    # =====================================
    # Azure Blob Storage (Required)
    # =====================================
    AZURE_STORAGE_CONNECTION_STRING: str
    AZURE_STORAGE_CONTAINER_NAME: str

    # =====================================
    # Azure Content Understanding (Required)
    # =====================================
    AZURE_ENDPOINT: str
    AZURE_API_VERSION: str
    AZURE_SUBSCRIPTION_KEY: str
    WIND_MIT_ANALYZER_ID: str
    MORTGAGE_ANALYZER_ID: str

    # =====================================
    # Azure Document Intelligence
    # =====================================
    DOCINT_ENDPOINT: Optional[str] = None
    DOCINT_SUBSCRIPTION_KEY: Optional[str] = None

    # =====================================
    # AWS Bedrock
    # =====================================
    BEDROCK_CLAUDE_MODEL: Optional[str] = None

    # =====================================
    # Logging / Debug
    # =====================================
    LOG_LEVEL: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"

    # =====================================
    # Pydantic Config
    # =====================================
    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore"
    )

    # =====================================
    # Validators (Production Safety)
    # =====================================

    @field_validator("AZURE_ENDPOINT")
    @classmethod
    def validate_endpoint(cls, v: str):
        if not v.startswith("https://"):
            raise ValueError("AZURE_ENDPOINT must start with https://")
        return v.rstrip("/")

    @field_validator("AZURE_API_VERSION")
    @classmethod
    def validate_api_version(cls, v: str):
        if not v:
            raise ValueError("AZURE_API_VERSION cannot be empty")
        return v

    @field_validator("AZURE_STORAGE_CONTAINER_NAME")
    @classmethod
    def validate_container(cls, v: str):
        if " " in v:
            raise ValueError("Container name should not contain spaces")
        return v.lower()

    # =====================================
    # Helper Properties
    # =====================================

    @property
    def is_dev(self) -> bool:
        return self.APP_ENV == "dev"

    @property
    def is_prod(self) -> bool:
        return self.APP_ENV == "prod"

    @property
    def is_stage(self) -> bool:
        return self.APP_ENV == "stage"


# =====================================
# Cached Singleton (Important 🚀)
# =====================================
@lru_cache
def get_settings() -> Settings:
    return Settings()


# Global instance (safe to import anywhere)
settings = get_settings()
