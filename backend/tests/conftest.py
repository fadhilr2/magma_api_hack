import json
import os
from pathlib import Path

import pytest

# Set before any app import: app.main builds the app at import time.
# Tests never read backend/.env and never call the live MAGMA API.
os.environ.setdefault("APP_SECRET", "test-secret-" + "x" * 40)
os.environ.setdefault("WATCHER_ENABLED", "false")

FIXTURES = Path(__file__).parent / "fixtures"

# Seeded console accounts (Phase 3).
PASSWORDS = {"operator": "operator-pass-123", "koordinator": "koordinator-pass-123"}
# Secure cookies are only sent back over https.
TEST_BASE_URL = "https://testserver"


@pytest.fixture
def settings(tmp_path):
    from app.config import Settings

    return Settings(
        _env_file=None,
        app_secret="test-secret-" + "x" * 40,
        database_path=tmp_path / "test.db",
        frontend_dist=tmp_path / "no-console",  # tests never serve the real build
        magma_app_id=None,
        magma_secret_key=None,
        watcher_enabled=False,
        seed_operator_password=PASSWORDS["operator"],
        seed_coordinator_password=PASSWORDS["koordinator"],
    )


@pytest.fixture
def client(settings):
    from fastapi.testclient import TestClient

    from app.main import create_app

    with TestClient(create_app(settings), base_url=TEST_BASE_URL) as c:
        yield c


def login(c, username: str = "operator"):
    """Log a TestClient in. Also sets X-Requested-With on the client, as the console does."""
    c.headers["X-Requested-With"] = "XMLHttpRequest"
    r = c.post("/api/auth/login", json={"username": username, "password": PASSWORDS[username]})
    assert r.status_code == 200, r.text
    return r


def load_fixture(name: str):
    """Load a fixture extracted from the Postman collection."""
    text = (FIXTURES / name).read_text(encoding="utf-8")
    return json.loads(text) if name.endswith(".json") else text


# --- Shared MAGMA test helpers (fake clock, mocked client) ------------------

BASE = "https://magma.test/data"
LOGIN_URL = f"{BASE}/api/login/stakeholder"
TEST_APP_ID = "11111111-2222-3333-4444-555555555555"
TEST_SECRET = "very-secret-key-value"
TEST_TOKEN = "issued-token-abc"


class FakeClock:
    """Controllable UTC clock; ``sleep`` advances it instead of waiting."""

    def __init__(self, start=None):
        from datetime import UTC, datetime

        self.now = start or datetime(2026, 12, 11, 3, 0, tzinfo=UTC)

    def __call__(self):
        return self.now

    def advance(self, **kw):
        from datetime import timedelta

        self.now += timedelta(**kw)

    async def sleep(self, seconds: float):
        self.advance(seconds=seconds)


def login_ok():
    import httpx

    return httpx.Response(200, json={"token": TEST_TOKEN, "type": "Bearer", "days_remaining": 600,
                                     "expired_at": "2028-04-09 00:00:00"})


@pytest.fixture
def clock():
    return FakeClock()


@pytest.fixture
def cfg(settings):
    """Settings with MAGMA credentials and a fake base URL."""
    from pydantic import SecretStr

    return settings.model_copy(update={
        "magma_base_url": BASE,
        "magma_app_id": TEST_APP_ID,
        "magma_secret_key": SecretStr(TEST_SECRET),
        "watch_volcano_codes": ["KRA"],
    })


@pytest.fixture
def engine(cfg):
    from app.db import create_tables, make_engine

    e = make_engine(cfg)
    create_tables(e)
    yield e
    e.dispose()


def make_client(cfg, engine, clock):
    import httpx

    from app.magma.client import MagmaClient

    return MagmaClient(cfg, engine, http=httpx.AsyncClient(base_url=cfg.magma_base_url),
                       clock=clock, sleep=clock.sleep)
