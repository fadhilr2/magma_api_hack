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
    # Built operator console, served at / when it exists (npm run build in frontend/).
    frontend_dist: Path = BACKEND_DIR.parent / "frontend" / "dist"

    # Seeded console accounts (created on start when missing; see app/auth/service.py)
    seed_operator_username: str = "operator"
    seed_operator_password: SecretStr | None = None
    seed_coordinator_username: str = "koordinator"
    seed_coordinator_password: SecretStr | None = None

    # Console sessions
    session_ttl_hours: int = Field(12, ge=1, le=24 * 30)
    # Browsers accept Secure cookies on http://localhost; set false only for
    # plain-HTTP hosts other than localhost.
    session_cookie_secure: bool = True
    # Demo deployments only: the login page offers one-click login as each seeded
    # account, and the header a role switch. Anyone who can open the site gets in.
    demo_login: bool = False

    # Watcher
    watcher_enabled: bool = False
    # Volcano codes to watch, comma-separated in env (e.g. "SMR,LEW").
    # Phase 6 moves this into area_config, seeded from here.
    watch_volcano_codes: Annotated[list[str], NoDecode] = []
    tz_display: str = "Asia/Jakarta"

    @field_validator("seed_operator_password", "seed_coordinator_password", mode="before")
    @classmethod
    def _seed_password(cls, v):
        if v is None or (isinstance(v, str) and not v.strip()):
            return None  # empty in .env means "not set"
        raw = v.get_secret_value() if isinstance(v, SecretStr) else str(v)
        if len(raw) < 8:
            raise ValueError("seed passwords need at least 8 characters")
        return v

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
