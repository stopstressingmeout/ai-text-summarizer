from pathlib import Path

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

ENV_FILE = Path(__file__).resolve().parent.parent / ".env"


class Settings(BaseSettings):
    """All app settings live here. Values are read from the .env file or the environment."""

    openai_api_key: SecretStr = SecretStr("")
    openai_model: str = "gpt-4o-mini"
    openai_base_url: str = ""
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    model_config = SettingsConfigDict(
        env_file=ENV_FILE,
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def api_key_is_set(self) -> bool:
        """True only if a real key was provided (not empty, not the placeholder)."""
        key = self.openai_api_key.get_secret_value()
        return bool(key) and key != "your-api-key-here"

    @property
    def cors_origin_list(self) -> list[str]:
        """The allowed websites as a clean list. Spaces and trailing slashes are removed."""
        origins = (origin.strip().rstrip("/") for origin in self.cors_origins.split(","))
        return [origin for origin in origins if origin]


settings = Settings()