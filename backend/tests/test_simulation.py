"""Phase 2 (F7 volcano) simulation, and the events/simulation/health API."""

import httpx
import pytest
import respx
from fastapi.testclient import TestClient

from app.hazards.volcano import VolcanoAdapter
from app.main import create_app
from app.simulation.service import SimulationService
from tests.conftest import BASE, LOGIN_URL, TEST_BASE_URL, load_fixture, login, login_ok, make_client

V2 = f"{BASE}/api/v2"
VOLCANOES = load_fixture("volcano_list__200.json")
STATUS_DATE = load_fixture("volcano_list_status_date__200.json")
VAR_KRA = load_fixture("volcano_var_code__200.json")
VAR_FILTER = load_fixture("volcano_var_filter__200.json")
VEN_FILTER = load_fixture("volcano_ven_filter__200.json")
VEN_ONE = load_fixture("volcano_ven_id__200.json")
VEN_ID = VEN_ONE["data"]["id"]


def mock_all(r):
    r.post(LOGIN_URL).mock(return_value=login_ok())
    r.get(f"{V2}/volcano/list").mock(return_value=httpx.Response(200, json=VOLCANOES))
    r.get(f"{V2}/volcano/list/status-date").mock(return_value=httpx.Response(200, json=STATUS_DATE))
    r.get(f"{V2}/volcano/var/KRA").mock(return_value=httpx.Response(200, json=VAR_KRA))
    r.get(f"{V2}/volcano/var/filter").mock(return_value=httpx.Response(200, json=VAR_FILTER))
    page = dict(VEN_FILTER, meta=dict(VEN_FILTER["meta"], last_page=1))
    r.get(f"{V2}/volcano/ven/filter").mock(return_value=httpx.Response(200, json=page))
    r.get(f"{V2}/volcano/ven/{VEN_ID}").mock(return_value=httpx.Response(200, json=VEN_ONE))


@pytest.fixture
def sim(cfg, engine, clock):
    with respx.mock(assert_all_called=False) as r:
        mock_all(r)
        yield SimulationService(VolcanoAdapter(make_client(cfg, engine, clock), clock), engine, clock)


async def test_candidates_list_level_changes_and_vens(sim):
    out = await sim.candidates("KRA")
    levels = [c for c in out if c["kind"] == "level_change"]
    vens = [c for c in out if c["kind"] == "eruption"]
    assert levels == [{
        "kind": "level_change", "code": "KRA", "name": "Anak Krakatau", "level": 3,
        "level_label": "Level III (Siaga)", "since": "2026-07-15",
        "label": "G. Anak Krakatau: Level III (Siaga) sejak 2026-07-15",
    }]
    assert len(vens) == len(VEN_FILTER["data"]) and vens[0]["ven_id"] == VEN_FILTER["data"][0]["id"]


async def test_candidates_without_code_skip_vens_and_sort_by_level(sim):
    out = await sim.candidates()
    assert all(c["kind"] == "level_change" for c in out)
    assert out[0]["level"] == 3 and out[-1]["level"] == 1


async def test_replayed_level_change_is_simulated_and_repeatable(sim, clock):
    a = await sim.run("level_change", "KRA")
    clock.advance(seconds=1)
    b = await sim.run("level_change", "KRA")
    assert a.id != b.id
    for e in (a, b):
        assert e.simulated is True
        assert e.dedupe_key.startswith("sim:volcano-level:KRA:3:2026-07-15:")
        assert e.payload["title"].startswith("SIMULASI: ")
        assert e.payload["flags"]["var_noticenumber"] == VAR_FILTER["data"][0]["laporan_terakhir"]["noticenumber"]


async def test_replayed_eruption(sim):
    e = await sim.run("eruption", "SMR", VEN_ID)
    assert e.simulated and e.subtype == "eruption" and e.source_id == VEN_ID
    assert e.dedupe_key.startswith(f"sim:ven:{VEN_ID}:")


# --- API -------------------------------------------------------------------


@pytest.fixture
def api(cfg):
    with respx.mock(assert_all_called=False) as r:
        mock_all(r)
        with TestClient(create_app(cfg), base_url=TEST_BASE_URL) as c:
            login(c, "operator")
            yield c, r


def test_api_simulate_then_list_events(api):
    c, _ = api
    r = c.post("/api/simulation", json={"kind": "eruption", "code": "smr", "ven_id": VEN_ID})
    assert r.status_code == 201, r.text
    assert r.json()["simulated"] is True
    r = c.post("/api/simulation", json={"kind": "level_change", "code": "KRA"})
    assert r.status_code == 201, r.text

    all_events = c.get("/api/events").json()
    assert [e["subtype"] for e in all_events] == ["level_change", "eruption"]  # newest first
    assert c.get("/api/events", params={"simulated": False}).json() == []
    detail = c.get(f"/api/events/{all_events[0]['id']}").json()
    assert detail["raw"]["volcano"]["ga_code"] == "KRA"
    assert c.get("/api/events/9999").status_code == 404


def test_api_validation_and_magma_errors(api):
    c, r = api
    assert c.post("/api/simulation", json={"kind": "eruption", "code": "SMR"}).status_code == 422
    assert c.post("/api/simulation", json={"kind": "level_change", "code": "K1"}).status_code == 422
    assert c.post("/api/simulation", json={"kind": "level_change", "code": "ZZZ"}).status_code == 404

    missing = "00000000-0000-4000-8000-000000000009"
    r.get(f"{V2}/volcano/ven/{missing}").mock(return_value=httpx.Response(404))
    assert c.post("/api/simulation", json={"kind": "eruption", "code": "SMR", "ven_id": missing}).status_code == 404

    down = "00000000-0000-4000-8000-00000000000a"
    r.get(f"{V2}/volcano/ven/{down}").mock(return_value=httpx.Response(503))
    resp = c.post("/api/simulation", json={"kind": "eruption", "code": "SMR", "ven_id": down})
    assert resp.status_code == 503 and "MAGMA unavailable" in resp.json()["detail"]


def test_api_candidates(api):
    c, _ = api
    out = c.get("/api/simulation/candidates", params={"code": "KRA"}).json()
    assert {x["kind"] for x in out} == {"level_change", "eruption"}


def test_health_shows_watcher(api):
    c, _ = api
    body = c.get("/api/health").json()
    assert body["watcher"]["watched_codes"] == ["KRA"]
    assert body["watcher"]["running"] is False  # WATCHER_ENABLED is false in tests
    assert body["watcher"]["jobs"] == {}
