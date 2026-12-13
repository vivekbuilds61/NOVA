
import math
from functools import lru_cache

from pydantic import (
    field_validator,
    model_validator,
)
from pydantic_settings import (
    BaseSettings,
    SettingsConfigDict,
)


class Settings(BaseSettings):
    app_name: str = "NOVA"
    env: str = "development"
    api_key: str = ""
    allow_unauthenticated_development: bool = False
    database_path: str = "./data/nova.sqlite3"
    cors_origins: str = (
        "http://localhost:5173,http://127.0.0.1:5173"
    )

    model_provider: str = "mock"
    openai_api_key: str = ""
    openai_model: str = "gpt-4.1-mini"

    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "qwen2.5:7b"

    model_timeout_seconds: float = 45.0
    model_max_retries: int = 2

    enable_tool_execution: bool = False

    model_config = SettingsConfigDict(
        env_file=".env",
        env_prefix="NOVA_",
        extra="ignore",
    )

    @field_validator("env")
    @classmethod
    def valid_environment(cls, value):
        value = value.lower().strip()

        if value not in {
            "development",
            "testing",
            "production",
        }:
            raise ValueError(
                "NOVA_ENV must be development, testing or production"
            )

        return value

    @field_validator("model_provider")
    @classmethod
    def valid_provider(cls, value):
        value = value.lower().strip()

        if value not in {"mock", "ollama", "openai"}:
            raise ValueError(
                "NOVA_MODEL_PROVIDER must be mock, ollama or openai"
            )

        return value

    @field_validator("model_timeout_seconds")
    @classmethod
    def valid_model_timeout(cls, value: float) -> float:
        if not math.isfinite(value) or value <= 0:
            raise ValueError(
                "NOVA_MODEL_TIMEOUT_SECONDS must be a positive finite number"
            )

        return value

    @field_validator("model_max_retries")
    @classmethod
    def valid_model_max_retries(cls, value: int) -> int:
        if isinstance(value, bool) or value < 0 or value > 2:
            raise ValueError(
                "NOVA_MODEL_MAX_RETRIES must be between 0 and 2"
            )

        return value

    @model_validator(mode="after")
    def secure_production(self):
        if self.env == "production":
            normalized_key = self.api_key.strip()

            if not normalized_key:
                raise ValueError(
                    "NOVA_API_KEY is required in production"
                )

            if len(normalized_key) < 32:
                raise ValueError(
                    "Production API key must contain at least 32 characters"
                )

            weak_keys = {
                "password",
                "123456",
                "nova123",
                "changeme",
                "your-api-key",
                "secret",
            }

            if normalized_key.lower() in weak_keys:
                raise ValueError(
                    "Production API key cannot be a weak placeholder"
                )

        if self.enable_tool_execution:
            raise ValueError(
                "Tool execution is disabled in this Phase 1 release"
            )

        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
