import json
import os
from pathlib import Path

import pytest

# Set before any app import: app.main builds the app at import time.
# Tests never read backend/.env and never call the live MAGMA API.
os.environ.setdefault("APP_SECRET", "test-secret-" + "x" * 40)
os.environ.setdefault("WATCHER_ENABLED", "false")

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture
def settings(tmp_path):
    from app.config import Settings

    return Settings(
        _env_file=None,
        app_secret="test-secret-" + "x" * 40,
        database_path=tmp_path / "test.db",
        magma_app_id=None,
        magma_secret_key=None,
        watcher_enabled=False,
    )


@pytest.fixture
def client(settings):
    from fastapi.testclient import TestClient

    from app.main import create_app

    with TestClient(create_app(settings)) as c:
        yield c


def load_fixture(name: str):
    """Load a fixture extracted from the Postman collection."""
    text = (FIXTURES / name).read_text(encoding="utf-8")
    return json.loads(text) if name.endswith(".json") else text
