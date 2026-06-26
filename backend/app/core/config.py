from functools import lru_cache
import os
from pathlib import Path

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "ForkMind"
    environment: str = "local"
    database_url: str = "sqlite:///./forkmind.db"
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    cognee_mode: str = Field(
        default="auto",
        description="auto, real, or fallback. auto uses real Cognee when importable.",
    )
    cognee_tested_version: str = "1.2.1"
    fallback_store_path: str = "backend/data/fallback_memory.json"
    cognee_data_root_directory: str = "backend/data/cognee_data"
    cognee_system_root_directory: str = "backend/data/cognee_system"
    cognee_cache_root_directory: str = "backend/data/cognee_cache"
    cognee_logs_dir: str = "backend/logs"
    enable_backend_access_control: str = "false"

    llm_provider: str = "openai"
    llm_api_key: str | None = None
    llm_model: str = "gpt-4o-mini"
    llm_endpoint: str | None = None
    llm_timeout_seconds: int = 20

    embedding_provider: str | None = None
    embedding_model: str | None = None
    embedding_dimensions: int | None = None
    embedding_endpoint: str | None = None
    embedding_api_key: str | None = None
    huggingface_tokenizer: str | None = None

    memory_max_length: int = 2000
    api_timeout_seconds: int = 30

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @field_validator("embedding_dimensions", mode="before")
    @classmethod
    def empty_embedding_dimensions_to_none(cls, value: object) -> object:
        if value == "":
            return None
        return value

    @property
    def fallback_store(self) -> Path:
        return Path(self.fallback_store_path)

    @property
    def has_real_cognee_config(self) -> bool:
        if self.llm_provider.lower() == "ollama":
            return bool(self.llm_model and self.llm_endpoint and self.llm_api_key)
        return bool(self.llm_api_key)

    @property
    def real_cognee_missing(self) -> list[str]:
        missing: list[str] = []
        if self.llm_provider.lower() == "ollama":
            if not self.llm_model:
                missing.append("LLM_MODEL")
            if not self.llm_endpoint:
                missing.append("LLM_ENDPOINT")
            if not self.llm_api_key:
                missing.append("LLM_API_KEY")
        elif not self.llm_api_key:
            missing.append("LLM_API_KEY")
        return missing


@lru_cache
def get_settings() -> Settings:
    return Settings()


def apply_cognee_environment(settings: Settings) -> None:
    """Set Cognee's process env defaults before importing the cognee package."""

    path_defaults = {
        "DATA_ROOT_DIRECTORY": settings.cognee_data_root_directory,
        "SYSTEM_ROOT_DIRECTORY": settings.cognee_system_root_directory,
        "CACHE_ROOT_DIRECTORY": settings.cognee_cache_root_directory,
        "COGNEE_LOGS_DIR": settings.cognee_logs_dir,
    }
    for key, value in path_defaults.items():
        if not os.environ.get(key):
            resolved = Path(value)
            if not resolved.is_absolute():
                resolved = Path.cwd() / resolved
            resolved.mkdir(parents=True, exist_ok=True)
            os.environ[key] = str(resolved)

    if not os.environ.get("ENABLE_BACKEND_ACCESS_CONTROL"):
        os.environ["ENABLE_BACKEND_ACCESS_CONTROL"] = settings.enable_backend_access_control
