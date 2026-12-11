"""Settings read from environment variables and backend/.env (docs/backend_architecture.md §14)."""

from functools import lru_cache
from pathlib import Path
from typing import Annotated

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BACKEND_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # MAGMA API. Credentials are optional so the app can start without them;
    # /api/health reports whether they are configured.
    magma_base_url: str = "https://vsi.esdm.go.id/data"
    magma_app_id: str | None = None
    magma_secret_key: SecretStr | None = None

    # App
    app_secret: SecretStr = Field(min_length=32)
    public_base_url: str = "http://localhost:8000"
    database_path: Path = Path("./data/app.db")

    # Seeded accounts (used from Phase 3)
    seed_operator_username: str = "operator"
    seed_operator_password: SecretStr | None = None
    seed_coordinator_username: str = "koordinator"
    seed_coordinator_password: SecretStr | None = None

    # Watcher
    watcher_enabled: bool = False
    # Volcano codes to watch, comma-separated in env (e.g. "SMR,LEW").
    # Phase 6 moves this into area_config, seeded from here.
    watch_volcano_codes: Annotated[list[str], NoDecode] = []
    tz_display: str = "Asia/Jakarta"

    @field_validator("watch_volcano_codes", mode="before")
    @classmethod
    def _split_codes(cls, v):
        if isinstance(v, str):
            v = v.split(",")
        return [c.strip().upper() for c in (v or []) if c and c.strip()]

    @property
    def magma_credentials_configured(self) -> bool:
        return bool(self.magma_app_id and self.magma_secret_key and self.magma_secret_key.get_secret_value())

    @property
    def database_file(self) -> Path:
        """Database path; relative paths are resolved from the backend folder."""
        path = self.database_path
        return path if path.is_absolute() else (BACKEND_DIR / path).resolve()


@lru_cache
def get_settings() -> Settings:
    return Settings()
