from functools import lru_cache
from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    app_name: str = "NOVA"
    env: str = "development"
    api_key: str = ""
    database_path: str = "./data/nova.sqlite3"
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    model_provider: str = "mock"
    openai_api_key: str = ""
    openai_model: str = "gpt-4.1-mini"
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "qwen2.5:7b"
    model_timeout_seconds: float = 45.0
    enable_tool_execution: bool = False
    model_config = SettingsConfigDict(env_file=".env", env_prefix="NOVA_", extra="ignore")

    @field_validator("model_provider")
    @classmethod
    def valid_provider(cls, value):
        value = value.lower().strip()
        if value not in {"mock", "ollama", "openai"}:
            raise ValueError("NOVA_MODEL_PROVIDER must be mock, ollama or openai")
        return value

    @model_validator(mode="after")
    def secure_production(self):
        if self.env.lower() == "production" and not self.api_key:
            raise ValueError("NOVA_API_KEY is required in production")
        if self.enable_tool_execution:
            raise ValueError("Tool execution is disabled in this Phase 1 release")
        return self

@lru_cache
def get_settings():
    return Settings()
