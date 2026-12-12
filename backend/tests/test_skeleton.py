import json

import pytest
from pydantic import ValidationError

from tests.conftest import FIXTURES, load_fixture, login


def test_health_ok(client):
    login(client)
    r = client.get("/api/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert body["magma"]["status"] == "not_configured"
    assert body["magma"]["budget"]["used_today"] == 0
    assert body["magma"]["token"]["present"] is False


def test_database_created_with_wal(client, settings):
    db = settings.database_file
    assert db.exists()
    with client.app.state.engine.connect() as conn:
        mode = conn.exec_driver_sql("PRAGMA journal_mode").scalar()
    assert mode.lower() == "wal"


def test_secret_not_in_repr(settings):
    from app.config import Settings

    s = Settings(_env_file=None, app_secret="s" * 40, magma_app_id="id", magma_secret_key="topsecret")
    assert "topsecret" not in repr(s)
    assert s.magma_credentials_configured is True


def test_short_app_secret_rejected():
    from app.config import Settings

    with pytest.raises(ValidationError):
        Settings(_env_file=None, app_secret="short")


# Endpoints the MVP uses (description.md §6) must have a fixture.
MVP_FIXTURES = [
    "login_stakeholder__200.json",
    "home_esdm__200.json",
    "volcano_list__200.json",
    "volcano_list_status_date__200.json",
    "volcano_var_code__200.json",
    "volcano_var_filter__200.json",
    "volcano_ven_id__200.json",
    "volcano_ven_filter__200.json",
    "volcano_visual__200.json",
    "volcano_helicorder__200.json",
    "press_release__200.json",
    "press_release_route__200.json",
    "ground_movement_id__200.json",
    "ground_movement_filter__200.json",
    "earthquake_tsunami_id__200.json",
    "earthquake_tsunami_filter__200.json",
    "area_provinces__200.json",
    "area_provinces_id_cities__200.json",
    "public_geohazard_my_location__200.json",
]


@pytest.mark.parametrize("name", MVP_FIXTURES)
def test_mvp_fixture_exists(name):
    assert (FIXTURES / name).exists(), f"missing {name}; run scripts/extract_fixtures.py"
    load_fixture(name)


def test_fixture_index_lists_every_file():
    index = json.loads((FIXTURES / "index.json").read_text(encoding="utf-8"))
    files = {p.name for p in FIXTURES.iterdir() if p.name != "index.json"}
    assert files == set(index)
