"""Application settings read from environment variables or backend/.env."""

from functools import lru_cache
from pathlib import Path

from pydantic import SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    """Runtime configuration. Secrets stay in the environment, never in code."""

    model_config = SettingsConfigDict(
        env_file=BACKEND_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Bridgeform API"
    app_version: str = "0.1.0"
    environment: str = "local"
    skills_path: Path = BACKEND_DIR / "data" / "skills.json"
    concepts_path: Path = BACKEND_DIR / "data" / "concepts.json"
    transfer_rules_path: Path = BACKEND_DIR / "data" / "transfer_rules.json"
    bridges_path: Path = BACKEND_DIR / "data" / "bridges.json"
    stacks_path: Path = BACKEND_DIR / "data" / "stacks.json"
    database_url: str = f"sqlite:///{(BACKEND_DIR / 'data' / 'bridgeform.db').as_posix()}"

    # LLM provider (OpenAI-compatible API).
    llm_base_url: str = "https://api.openai.com/v1"
    llm_api_key: SecretStr | None = None
    llm_model: str = "gpt-4o-mini"
    llm_timeout_seconds: float = 8.0
    # Some gateways/models only accept the default temperature; tune without code.
    llm_temperature: float = 0.4

    # Langfuse tracing is optional. Leave the keys empty to disable it.
    langfuse_public_key: str | None = None
    langfuse_secret_key: SecretStr | None = None
    langfuse_host: str = "https://cloud.langfuse.com"

    @field_validator("llm_api_key", "langfuse_secret_key", mode="before")
    @classmethod
    def _blank_secret_is_none(cls, value: object) -> object:
        if isinstance(value, str) and not value.strip():
            return None
        return value

    @property
    def llm_configured(self) -> bool:
        return bool(self.llm_api_key and self.llm_api_key.get_secret_value().strip())

    @property
    def tracing_configured(self) -> bool:
        return bool(self.langfuse_public_key and self.langfuse_secret_key)


@lru_cache
def get_settings() -> Settings:
    """Return one cached Settings instance for the process."""
    return Settings()
