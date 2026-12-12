"""Phase 8: verification panel (F2)."""

from datetime import UTC, datetime

import httpx
import pytest

from app.drafting.verification import VerificationService
from app.models import Draft
from tests.conftest import load_fixture, make_client
from tests.test_localise import api, mocked_magma, simulate_kra  # noqa: F401  (fixtures)
from tests.test_simulation import V2

VISUAL = load_fixture("volcano_visual__200.json")
HELICORDER = load_fixture("volcano_helicorder__200.json")
PRESS = load_fixture("press_release__200.json")


def mock_verification(r):
    routes = {
        "visual": r.get(f"{V2}/volcano/visual").mock(return_value=httpx.Response(200, json=VISUAL)),
        "helicorder": r.get(f"{V2}/volcano/helicorder").mock(return_value=httpx.Response(200, json=HELICORDER)),
        "press": r.get(f"{V2}/press-release").mock(return_value=httpx.Response(200, json=PRESS)),
    }
    return routes


@pytest.fixture
def panel(api):  # noqa: F811
    routes = mock_verification(api.mocked)
    d = simulate_kra(api)
    return api, d, routes


def test_panel_shows_images_press_and_links(panel):
    c, d, routes = panel
    r = c.get(f"/api/drafts/{d['id']}/verification")
    assert r.status_code == 200, r.text
    v = r.json()
    kra_cams = [x for x in VISUAL["data"]["data"] if x["volcano_code"] == "KRA"]
    assert [x["id"] for x in v["cameras"]["items"]] == [x["id"] for x in kra_cams]
    assert v["cameras"]["items"][0]["image_url"] == kra_cams[0]["urls"][-1]
    kra_seis = [x for x in HELICORDER["data"]["data"] if x["volcano_code"] == "KRA"]
    assert [x["scnl"] for x in v["seismographs"]["items"]] == [x["scnl"] for x in kra_seis]
    assert v["seismographs"]["items"][0]["image_url"] == kra_seis[0]["preview"]["url"]
    assert v["press_releases"]["items"][0] == {
        "title": PRESS["data"][0]["title"], "date": PRESS["data"][0]["date"],
        "letter_number": PRESS["data"][0]["letter_number"], "url": PRESS["data"][0]["detail_url"]}
    assert v["reports"][0]["url"] == d["locked"]["source_url"]
    assert all(v[k]["error"] is None for k in ("cameras", "seismographs", "press_releases"))

    # The draft's volcano is the filter sent to MAGMA.
    assert routes["visual"].calls.last.request.url.params["volcano_code"] == "KRA"
    assert routes["press"].calls.last.request.url.params["volcode"] == "KRA"


def test_panel_is_cached(panel):
    c, d, routes = panel
    c.get(f"/api/drafts/{d['id']}/verification")
    c.get(f"/api/drafts/{d['id']}/verification")
    assert routes["visual"].call_count == 1 and routes["helicorder"].call_count == 1
    assert routes["press"].call_count == 1


def test_one_failing_section_keeps_the_others(panel):
    c, d, routes = panel
    routes["press"].mock(return_value=httpx.Response(400, json={"message": "bad"}))
    v = c.get(f"/api/drafts/{d['id']}/verification").json()
    assert v["press_releases"]["items"] == [] and "MagmaError" in v["press_releases"]["error"]
    assert v["cameras"]["items"] and v["seismographs"]["items"]


async def test_stale_frames_are_flagged(mocked_magma, cfg, engine, clock):  # noqa: F811
    mock_verification(mocked_magma)
    clock.now = datetime(2026, 8, 3, 7, 30, tzinfo=UTC)  # 6 min after KRA's newest frame
    svc = VerificationService(make_client(cfg, engine, clock), clock)
    draft = Draft(id=1, event_id=1, subject_code="KRA", hazard="volcano", subtype="level_change",
                  locked_json={"title": "x", "source_url": None}, editable_json={},
                  created_at=clock.now, updated_at=clock.now)
    v = await svc.for_draft(draft)
    stale = {c["id"]: c["stale"] for c in v["cameras"]["items"]}
    assert stale["KRA:LV93:CCTV:0"] is False  # captured 07:24:24
    clock.now = datetime(2026, 8, 3, 9, 0, tzinfo=UTC)
    v = await VerificationService(make_client(cfg, engine, clock), clock).for_draft(draft)
    assert all(c["stale"] for c in v["cameras"]["items"])


def test_unknown_draft_is_404(api):  # noqa: F811
    assert api.get("/api/drafts/999/verification").status_code == 404
