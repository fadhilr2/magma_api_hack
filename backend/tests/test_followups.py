"""Phase 9: landslide and earthquake follow-ups (adapters, watcher jobs, drafts, simulation)."""

import copy
from datetime import UTC, datetime

import httpx
import pytest
import respx
from sqlmodel import Session, select

from app.drafting.builder import DISCLAIMER, SOURCE, TSUNAMI_NOTE, DraftBuilder
from app.drafting.outputs import render_outputs
from app.drafting.service import DraftService
from app.hazards.earthquake import EarthquakeAdapter, distance_km
from app.hazards.ground_movement import GroundMovementAdapter, recommendation_of
from app.models import AreaConfig, Draft, Event, Village
from app.timeutil import utcnow
from app.watcher.jobs import (
    EQ_BASELINE,
    GM_BASELINE,
    GM_PENDING,
    JOB_EARTHQUAKES,
    JOB_GROUND_MOVEMENT,
    JOB_HIGHLIGHTS,
    Watcher,
)
from tests.conftest import LOGIN_URL, load_fixture, login_ok, make_client
from tests.test_drafting import mocked_magma  # noqa: F401  (fixture used by `api`)
from tests.test_localise import add_village, api  # noqa: F401  (fixture)
from tests.test_simulation import V2

GM_FILTER = load_fixture("ground_movement_filter__200.json")
GM_DETAIL = load_fixture("ground_movement_id__200.json")
GM_ID = GM_DETAIL["data"]["laporan"]["id"]
EQ_FILTER = load_fixture("earthquake_tsunami_filter__200.json")
EQ_DETAIL = load_fixture("earthquake_tsunami_id__200.json")
HOME = load_fixture("home_esdm__200.json")

# Study 3 in the filter fixture: epicentre -9.2, 110.39 (south of Yogyakarta).
EQ_NEAR = EQ_FILTER["data"][2]
EQ_FAR = EQ_FILTER["data"][0]  # -4.4, 132.49 (Tual, Maluku)
VILLAGE_LAT, VILLAGE_LNG = -8.9, 110.39  # about 33 km north of EQ_NEAR


def page(items):
    body = copy.deepcopy(GM_FILTER)
    body["data"] = items
    body["meta"]["last_page"] = 1
    return body


def gm_item(report_id=GM_ID, **extra):
    item = copy.deepcopy(GM_FILTER["data"][0])
    item.update(id=report_id, **extra)
    return item


def gm_detail(report_id=GM_ID, rekomendasi="keep"):
    body = copy.deepcopy(GM_DETAIL)
    body["data"]["laporan"]["id"] = report_id
    if rekomendasi != "keep":
        body["data"]["rekomendasi"] = rekomendasi
    return body


def eq_item(base=EQ_NEAR, **extra):
    item = copy.deepcopy(base)
    item.update(extra)
    return item


@pytest.fixture
def mocked():
    with respx.mock(assert_all_called=False) as r:
        r.post(LOGIN_URL).mock(return_value=login_ok())
        yield r


@pytest.fixture
def drafts(cfg, engine, clock):
    return DraftService(engine, DraftBuilder(cfg, clock), clock)


@pytest.fixture
def watcher(cfg, engine, clock, drafts):
    return Watcher(cfg, make_client(cfg, engine, clock), engine, clock, drafts=drafts)


def set_area(engine, **fields):
    with Session(engine) as db:
        db.add(AreaConfig(id=1, province_id="34", province_name="DI YOGYAKARTA", city_id="3402",
                          city_name="KABUPATEN BANTUL", volcano_codes=["MER"], updated_at=utcnow(), **fields))
        db.commit()


def add_row_village(engine, name="Parangtritis", lat=VILLAGE_LAT, lng=VILLAGE_LNG, zones=None):
    now = utcnow()
    with Session(engine) as db:
        db.add(Village(name=name, lat=lat, lng=lng, zones_json=zones, created_at=now, updated_at=now))
        db.commit()


def all_rows(engine, model):
    with Session(engine) as db:
        return list(db.exec(select(model).order_by(model.id)).all())


# --- adapters --------------------------------------------------------------------------------


def test_landslide_recommendation_is_the_detail_list_as_plain_text():
    text = recommendation_of(GM_DETAIL["data"])
    assert text.startswith("Kesimpulan dan Rekomendasi")
    assert "<" not in text and "&deg;" not in text and "°" in text
    assert recommendation_of({"rekomendasi": None}) is None
    assert recommendation_of({"rekomendasi": []}) is None


def test_landslide_event_from_detail_and_list_item(cfg, engine, clock):
    ev = GroundMovementAdapter(make_client(cfg, engine, clock), clock).event(GM_DETAIL["data"], gm_item())
    assert ev.dedupe_key == f"gm:{GM_ID}" and ev.kind == "follow_up" and ev.subtype == "landslide"
    assert ev.local_time_label == "25 Nov 2026 12:21 WIB"
    assert ev.occurred_at_utc == datetime(2026, 11, 25, 5, 21, tzinfo=UTC)
    assert ev.flags["place"] == "Desa/Kel. Margamukti, Kec. Talaga, Kabupaten Majalengka, Jawa Barat"
    assert "  " not in ev.title  # MAGMA's double spaces collapsed
    assert ev.source_url.endswith(f"/landslide/investigation/{GM_ID}/detail")


def test_landslide_without_recommendation_is_no_event(cfg, engine, clock):
    adapter = GroundMovementAdapter(make_client(cfg, engine, clock), clock)
    assert adapter.event(gm_detail(rekomendasi=None)["data"]) is None


def test_earthquake_event_from_list_item(cfg, engine, clock):
    ev = EarthquakeAdapter(make_client(cfg, engine, clock), clock).event(EQ_FAR)
    assert ev.dedupe_key == f"eq:{EQ_FAR['id']}" and ev.kind == "follow_up"
    assert ev.flags["magnitude_label"] == "M 5,3" and ev.flags["depth_km"] == 10.0
    assert ev.occurred_at_utc == datetime(2026, 10, 29, 20, 32, 13, tzinfo=UTC)  # 03:32:13 WIB
    assert ev.local_time_label == "30 Okt 2026 03:32 WIB"
    assert ev.recommendation.startswith("1. Masyarakat diimbau untuk tetap tenang")
    assert "<" not in ev.recommendation and "<" not in ev.description
    assert ev.flags["tsunami_potential"] is False


def test_distance():
    # Jakarta (Monas) to Bandung (Gedung Sate): about 117 km.
    assert 110 < distance_km(-6.1754, 106.8272, -6.9025, 107.6188) < 125
    assert distance_km(VILLAGE_LAT, VILLAGE_LNG, EQ_NEAR["latitude"], EQ_NEAR["longitude"]) == pytest.approx(33.4, 0.1)


# --- watcher: earthquakes ------------------------------------------------------------------


async def test_earthquake_sweep_seeds_then_keeps_only_studies_within_radius(mocked, watcher, engine):
    add_row_village(engine)
    route = mocked.get(f"{V2}/earthquake-tsunami/filter")
    route.mock(return_value=httpx.Response(200, json=page([EQ_FAR])))
    assert await watcher.sweep_earthquakes() == 0  # first run: baseline only
    assert watcher.store.get(EQ_BASELINE) == [EQ_FAR["id"]]

    near = eq_item(id="11111111-0000-0000-0000-000000000001")
    far = eq_item(EQ_FAR, id="11111111-0000-0000-0000-000000000002")
    route.mock(return_value=httpx.Response(200, json=page([EQ_FAR, near, far])))
    assert await watcher.sweep_earthquakes() == 1
    events = all_rows(engine, Event)
    assert [e.dedupe_key for e in events] == [f"eq:{near['id']}"]
    state = watcher.job_states()[JOB_EARTHQUAKES]
    assert state["ok"] and state["note"] == "1 outside 50 km"
    assert set(watcher.store.get(EQ_BASELINE)) == {EQ_FAR["id"], near["id"], far["id"]}

    (draft,) = all_rows(engine, Draft)
    v = draft.locked_json["villages"][0]
    assert v["distance_km"] == pytest.approx(33.4, 0.1)
    assert any(f.startswith("Desa terdekat: Parangtritis, ±33 km") for f in draft.locked_json["facts"])

    assert await watcher.sweep_earthquakes() == 0  # nothing new
    assert len(all_rows(engine, Event)) == 1


async def test_earthquake_radius_comes_from_the_area(mocked, watcher, engine):
    set_area(engine, eq_radius_km=20)
    add_row_village(engine)
    route = mocked.get(f"{V2}/earthquake-tsunami/filter")
    route.mock(return_value=httpx.Response(200, json=page([])))
    await watcher.sweep_earthquakes()
    route.mock(return_value=httpx.Response(200, json=page([eq_item(id="11111111-0000-0000-0000-000000000003")])))
    assert await watcher.sweep_earthquakes() == 0  # 33 km > 20 km
    assert watcher.job_states()[JOB_EARTHQUAKES]["note"] == "1 outside 20 km"


async def test_earthquake_sweep_without_villages_creates_nothing(mocked, watcher, engine):
    route = mocked.get(f"{V2}/earthquake-tsunami/filter")
    route.mock(return_value=httpx.Response(200, json=page([])))
    await watcher.sweep_earthquakes()
    route.mock(return_value=httpx.Response(200, json=page([eq_item(id="11111111-0000-0000-0000-000000000004")])))
    assert await watcher.sweep_earthquakes() == 0
    assert "no active villages" in watcher.job_states()[JOB_EARTHQUAKES]["note"]


async def test_tsunami_potential_adds_the_bmkg_note(mocked, watcher, engine):
    add_row_village(engine)
    route = mocked.get(f"{V2}/earthquake-tsunami/filter")
    route.mock(return_value=httpx.Response(200, json=page([])))
    await watcher.sweep_earthquakes()
    item = eq_item(id="11111111-0000-0000-0000-000000000005", berpotensi_tsunami=True)
    route.mock(return_value=httpx.Response(200, json=page([item])))
    await watcher.sweep_earthquakes()
    (draft,) = all_rows(engine, Draft)
    assert TSUNAMI_NOTE in draft.locked_json["notes"]
    body = DraftBuilder.render_body(draft.locked_json, draft.editable_json)
    assert f"Catatan: {TSUNAMI_NOTE}" in body


# --- watcher: landslides --------------------------------------------------------------------


async def test_landslide_sweep_needs_the_area(mocked, watcher):
    assert await watcher.sweep_ground_movement() == 0
    assert "area not configured" in watcher.job_states()[JOB_GROUND_MOVEMENT]["note"]


async def test_landslide_waits_for_the_recommendation_then_drafts(mocked, watcher, engine, clock):
    set_area(engine)
    add_row_village(engine, zones={"ground_movement": {"level": "Tinggi", "keterangan": "..."}})
    route = mocked.get(f"{V2}/ground-movement/filter")
    route.mock(return_value=httpx.Response(200, json=page([])))
    await watcher.sweep_ground_movement()  # seeds an empty baseline
    assert route.calls[-1].request.url.params["province_id"] == "34"
    assert route.calls[-1].request.url.params["city_id"] == "3402"

    detail = mocked.get(f"{V2}/ground-movement/{GM_ID}")
    detail.mock(return_value=httpx.Response(200, json=gm_detail(rekomendasi=None)))
    route.mock(return_value=httpx.Response(200, json=page([gm_item()])))
    assert await watcher.sweep_ground_movement() == 0
    assert all_rows(engine, Event) == []  # PVMBG still evaluating: no draft
    assert GM_ID in watcher.store.get(GM_PENDING)
    assert watcher.store.get(GM_BASELINE) == [GM_ID]
    assert "1 waiting" in watcher.job_states()[JOB_GROUND_MOVEMENT]["note"]

    assert await watcher.recheck_pending() == 0  # still null
    detail.mock(return_value=httpx.Response(200, json=gm_detail()))
    assert await watcher.recheck_pending() == 1
    assert watcher.store.get(GM_PENDING) == {}
    (draft,) = all_rows(engine, Draft)
    locked = draft.locked_json
    assert locked["kind"] == "follow_up" and locked["level"] is None and locked["next_update_at"] is None
    assert "Lokasi: Desa/Kel. Margamukti" in "\n".join(locked["facts"])  # place kept from the list item
    assert locked["villages"][0]["zone_line"] == "Zona kerentanan gerakan tanah: Tinggi"


async def test_pending_landslides_are_dropped_after_14_days(mocked, watcher, clock):
    watcher.store.set(GM_PENDING, {GM_ID: {"since": clock().isoformat(), "summary": None}})
    clock.advance(days=15)
    assert await watcher.recheck_pending() == 0
    assert watcher.store.get(GM_PENDING) == {}


# --- watcher: highlights ----------------------------------------------------------------------


async def test_highlights_change_runs_the_earthquake_sweep(mocked, watcher, engine):
    home = mocked.get(f"{V2}/home/esdm")
    home.mock(return_value=httpx.Response(200, json=HOME))
    sweep = mocked.get(f"{V2}/earthquake-tsunami/filter")
    sweep.mock(return_value=httpx.Response(200, json=page([])))
    await watcher.poll_highlights()
    assert watcher.job_states()[JOB_HIGHLIGHTS]["note"] == "baseline seeded"
    await watcher.poll_highlights()
    assert sweep.call_count == 0  # no change

    changed = copy.deepcopy(HOME)
    changed["gempa_bumi"]["date"] = "2026-12-11 09:00:00"
    home.mock(return_value=httpx.Response(200, json=changed))
    await watcher.poll_highlights()
    assert sweep.call_count == 1
    assert watcher.job_states()[JOB_HIGHLIGHTS]["note"] == f"changed: ran {JOB_EARTHQUAKES}"


# --- drafts and outputs --------------------------------------------------------------------------


async def test_follow_up_message_and_outputs_carry_c4(mocked, watcher, engine):
    add_row_village(engine, zones={"earthquake": {"kelas": "Kawasan Rawan Bencana Gempabumi Rendah"},
                                   "tsunami": None})
    route = mocked.get(f"{V2}/earthquake-tsunami/filter")
    route.mock(return_value=httpx.Response(200, json=page([])))
    await watcher.sweep_earthquakes()
    route.mock(return_value=httpx.Response(200, json=page([eq_item(id="11111111-0000-0000-0000-000000000006")])))
    await watcher.sweep_earthquakes()
    (draft,) = all_rows(engine, Draft)
    locked, editable = draft.locked_json, draft.editable_json
    body = DraftBuilder.render_body(locked, editable)
    outputs = render_outputs(locked, editable)
    texts = [body, outputs["social"], outputs["whatsapp"][0]["text"], outputs["loudspeaker"][0]["text"]]
    for text in texts:
        assert SOURCE in text and DISCLAIMER in text
        assert "Pembaruan berikutnya: mengikuti laporan berikutnya di MAGMA Indonesia" in text
        assert "Masyarakat diimbau untuk tetap tenang" in text  # PVMBG's text, verbatim
        assert "KRB" not in text and "Tingkat aktivitas" not in text
    assert "Parangtritis*: ±33 km dari episentrum; Kawasan Rawan Bencana Gempabumi Rendah" in outputs["whatsapp"][0]["text"]
    assert "Zona</th>" in outputs["print_html"]


# --- simulation and rebuild via the API --------------------------------------------------------


def test_simulate_landslide_and_earthquake(api):  # noqa: F811
    c = api
    c.mocked.get(f"{V2}/ground-movement/filter").mock(return_value=httpx.Response(200, json=page([gm_item()])))
    c.mocked.get(f"{V2}/ground-movement/{GM_ID}").mock(return_value=httpx.Response(200, json=gm_detail()))
    c.mocked.get(f"{V2}/earthquake-tsunami/filter").mock(return_value=httpx.Response(200, json=EQ_FILTER))
    eq_id = EQ_DETAIL["data"]["id"]
    c.mocked.get(f"{V2}/earthquake-tsunami/{eq_id}").mock(return_value=httpx.Response(200, json=EQ_DETAIL))
    add_village(c, "Desa Uji", -7.0, lng=130.0)  # ~ 9 km from the EQ_DETAIL epicentre

    r = c.get("/api/simulation/candidates", params={"hazard": "ground_movement", "scope": "all"})
    assert r.status_code == 200 and r.json()[0]["source_id"] == GM_ID and r.json()[0]["in_area"] is False
    r = c.get("/api/simulation/candidates", params={"hazard": "earthquake"})
    assert r.status_code == 200 and len(r.json()) == len(EQ_FILTER["data"])
    assert all(x["nearest_village"] == "Desa Uji" for x in r.json())

    r = c.post("/api/simulation", json={"kind": "landslide", "source_id": GM_ID})
    assert r.status_code == 201, r.text
    d = c.get(f"/api/drafts/{r.json()['draft_id']}").json()
    assert d["simulated"] and d["locked"]["title"].startswith("SIMULASI: Laporan Pemeriksaan Lahan Relokasi")
    assert "SIMULASI - BUKAN KEJADIAN NYATA" in d["body"]

    r = c.post("/api/simulation", json={"kind": "earthquake", "source_id": eq_id})
    assert r.status_code == 201, r.text
    d = c.get(f"/api/drafts/{r.json()['draft_id']}").json()
    assert d["locked"]["villages"][0]["distance_km"] < 20
    assert "Kekuatan: M 5,5, kedalaman 130 km" in d["body"]

    r = c.post(f"/api/drafts/{d['id']}/rebuild")  # rebuild works for follow-ups too
    assert r.status_code == 200, r.text
    assert r.json()["version"] == d["version"] + 1


def test_simulating_a_landslide_without_recommendation_is_409(api):  # noqa: F811
    c = api
    c.mocked.get(f"{V2}/ground-movement/{GM_ID}").mock(
        return_value=httpx.Response(200, json=gm_detail(rekomendasi=None)))
    r = c.post("/api/simulation", json={"kind": "landslide", "source_id": GM_ID})
    assert r.status_code == 409 and "recommendation" in r.json()["detail"]


@pytest.mark.parametrize("body", [
    {"kind": "landslide"},
    {"kind": "earthquake", "code": "KRA"},
    {"kind": "level_change"},
])
def test_simulation_request_validation(api, body):  # noqa: F811
    assert api.post("/api/simulation", json=body).status_code == 422
