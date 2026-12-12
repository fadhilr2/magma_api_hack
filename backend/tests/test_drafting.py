"""Phase 4: draft generator (F3)."""

from datetime import timedelta

import httpx
import pytest
import respx
from fastapi.testclient import TestClient
from sqlmodel import Session, select

from app.drafting import reference as ref
from app.drafting.builder import DISCLAIMER, SOURCE, DraftBuilder
from app.drafting.service import DraftService
from app.hazards.text import to_plain_text
from app.hazards.volcano import VolcanoAdapter
from app.main import create_app
from app.models import Draft, DraftEvent
from app.simulation.service import SimulationService
from app.watcher.jobs import Watcher
from tests.conftest import TEST_BASE_URL, load_fixture, login, make_client
from tests.test_simulation import V2, VAR_FILTER, VEN_ID, VEN_ONE, mock_all

VEN_RAW = VEN_ONE["data"]
VAR_RAW = VAR_FILTER["data"][0]
SIMULASI = "SIMULASI - BUKAN KEJADIAN NYATA"


@pytest.fixture
def drafts(cfg, engine, clock):
    return DraftService(engine, DraftBuilder(cfg, clock), clock)


@pytest.fixture
def mocked_magma():
    with respx.mock(assert_all_called=False) as r:
        mock_all(r)
        yield r


@pytest.fixture
def adapter(mocked_magma, cfg, engine, clock):
    return VolcanoAdapter(make_client(cfg, engine, clock), clock)


@pytest.fixture
def sim(adapter, engine, clock, drafts):
    return SimulationService(adapter, engine, clock, drafts=drafts)


@pytest.fixture
def store(engine, clock):
    from app.watcher.detect import DetectionStore

    return DetectionStore(engine, clock)


def all_drafts(engine) -> list[Draft]:
    with Session(engine) as db:
        return list(db.exec(select(Draft).order_by(Draft.id)).all())


def draft_events(engine, draft_id) -> list[int]:
    with Session(engine) as db:
        return list(db.exec(select(DraftEvent.event_id).where(DraftEvent.draft_id == draft_id)).all())


def body(d: Draft) -> str:
    return DraftBuilder.render_body(d.locked_json, d.editable_json)


def real_eruption(adapter, store, drafts, ven_id: str, code: str = "SMR", **changes):
    """Store a detected (non-simulated) VEN event and draft it."""
    item = dict(VEN_RAW, id=ven_id, code_ga=code, **changes)
    row = store.store_event(adapter.eruption_event(item))
    return drafts.on_event(row)


# --- locked fields: PVMBG text word for word (C3), always-present parts (C4) ---


async def test_level_change_draft_quotes_magma_word_for_word(sim, engine):
    await sim.run("level_change", "KRA")
    [d] = all_drafts(engine)
    locked = d.locked_json
    expected = to_plain_text(VAR_RAW["laporan_terakhir"]["rekomendasi"])
    assert locked["recommendation"] == expected
    assert expected in body(d)
    assert locked["level_label"] == "Level III (Siaga)"  # from status-date, as MAGMA writes it
    assert locked["recommendation_source"]["noticenumber"] == VAR_RAW["laporan_terakhir"]["noticenumber"]


async def test_eruption_draft_quotes_magma_word_for_word(sim, engine):
    await sim.run("eruption", "SMR", VEN_ID)
    [d] = all_drafts(engine)
    expected = to_plain_text(VEN_RAW["rekomendasi"])
    assert d.locked_json["recommendation"] == expected
    assert expected in body(d)
    assert d.locked_json["level_label"] == VEN_RAW["tingkat_aktivitas"]
    assert d.locked_json["recommendation_source"] == {"report": "VEN", "id": VEN_ID}


async def test_every_body_has_source_times_and_disclaimer(sim, engine):
    await sim.run("level_change", "KRA")
    await sim.run("eruption", "SMR", VEN_ID)
    for d in all_drafts(engine):
        text = body(d)
        assert SOURCE in text and DISCLAIMER in text
        assert d.locked_json["issued_label"] in text
        assert d.locked_json["next_update_label"] in text
        assert d.locked_json["source_url"] in text
        assert text.count(SIMULASI) == 2  # top and bottom


def test_real_event_has_no_simulasi(adapter, store, drafts):
    d = real_eruption(adapter, store, drafts, "11111111-0000-4000-8000-000000000001")
    assert d.simulated is False
    assert "SIMULASI" not in body(d)


async def test_times_in_the_volcano_zone(sim, engine, clock):
    await sim.run("eruption", "SMR", VEN_ID)
    [d] = all_drafts(engine)
    assert d.locked_json["timezone"] == "Asia/Jakarta"  # VEN says WIB
    assert d.locked_json["issued_label"] == "11 Des 2026 10:00 WIB"  # 03:00 UTC


# --- next update ---------------------------------------------------------------


@pytest.mark.parametrize("label, hours", [
    ("Level I (Normal)", 24), ("Level II (Waspada)", 24), ("Level III (Siaga)", 6), ("Level IV (Awas)", 6),
])
def test_next_update_follows_magma_cadence(adapter, store, drafts, clock, label, hours):
    d = real_eruption(adapter, store, drafts, f"22222222-0000-4000-8000-00000000000{hours}{len(label)}",
                      tingkat_aktivitas=label)
    expected = clock() + timedelta(hours=hours)
    assert d.locked_json["next_update_at"] == expected.isoformat()


def test_unknown_level_has_no_next_update(adapter, store, drafts):
    d = real_eruption(adapter, store, drafts, "33333333-0000-4000-8000-000000000001", tingkat_aktivitas=None)
    assert d.locked_json["level"] is None and d.locked_json["next_update_at"] is None
    assert d.locked_json["level_tasks"] is None
    assert "Pembaruan berikutnya: mengikuti laporan berikutnya di MAGMA Indonesia" in body(d)


# --- reference material ----------------------------------------------------------


def test_level_from_magma_label():
    assert ref.level_from_label("Level III (Siaga)") == 3
    assert ref.level_from_label("Level IV (Awas)") == 4
    assert ref.level_from_label("Level I (Normal)") == 1
    assert ref.level_from_label("Siaga") is None and ref.level_from_label(None) is None


def test_every_reference_entry_cites_its_source():
    r = ref.reference()
    assert r.level_tasks.source["citation"] and r.level_tasks.source["table"].startswith("Tabel 5.6")
    assert {"andreastuti", "bnpb"} <= set(r.response_by_zone.sources)
    assert "Terjemahan" in r.response_by_zone.sources["andreastuti"]["translation_label"]
    for t in r.glossary.terms:
        assert t.source in r.glossary.sources and t.definition


async def test_draft_carries_level_tasks_and_responses(sim, engine):
    await sim.run("level_change", "KRA")  # Level III
    [d] = all_drafts(engine)
    tasks = d.locked_json["level_tasks"]
    assert tasks["items"] == ref.reference().level_tasks.levels[3].tasks
    assert tasks["source"]["table"].startswith("Tabel 5.6")
    resp = d.locked_json["response_by_zone"]
    assert resp["by_zone"]["original"].startswith("Communities in HZ I should improve their awareness")
    assert "Terjemahan" in resp["by_zone"]["translation_label"]
    assert resp["overall"]["respon_masyarakat"] == "Tidak ada aktivitas di daerah rawan bencana"
    # Operator material, not part of the public message.
    assert tasks["items"][1] not in body(d)


def test_glossary_only_terms_in_the_text_and_recommendation_untouched():
    rec = "Masyarakat di KRB III tidak beraktivitas. BPBD agar berkoordinasi."
    terms = [g["term"] for g in ref.glossary_for([rec], 2)]
    assert terms == ["Level II (Waspada)", "KRB III", "BPBD"]  # own level always; KRB I/II not matched
    assert rec == "Masyarakat di KRB III tidak beraktivitas. BPBD agar berkoordinasi."


async def test_glossary_is_a_separate_block(sim, engine):
    await sim.run("level_change", "KRA")
    [d] = all_drafts(engine)
    text = body(d)
    rec_end = text.index(d.locked_json["recommendation"]) + len(d.locked_json["recommendation"])
    assert text.index("Keterangan istilah:") > rec_end


# --- notes -----------------------------------------------------------------------


async def test_var_lag_note(sim, engine):
    # The fixture VAR (2026-07-14) is older than the level change (2026-07-15).
    await sim.run("level_change", "KRA")
    [d] = all_drafts(engine)
    note = f"Rekomendasi dari laporan {VAR_RAW['laporan_terakhir']['noticenumber']} (2026-07-14); laporan baru belum terbit."
    assert d.locked_json["notes"] == [note]
    assert note in body(d)


# --- attaching eruption bursts -------------------------------------------------------


def test_ven_burst_attaches_to_open_draft(adapter, store, drafts, engine, clock):
    a = real_eruption(adapter, store, drafts, "44444444-0000-4000-8000-000000000001")
    clock.advance(minutes=30)
    b = real_eruption(adapter, store, drafts, "44444444-0000-4000-8000-000000000002",
                      rekomendasi="Rekomendasi baru.")
    assert a.id == b.id and b.version == 2
    assert len(draft_events(engine, a.id)) == 2
    [att] = b.locked_json["attached_eruptions"]
    assert att["ven_id"] == "44444444-0000-4000-8000-000000000002"
    text = body(b)
    assert "Laporan erupsi berikutnya (1):" in text and "Rekomendasi baru." in text
    assert b.locked_json["updated_label"] in text
    assert b.locked_json["recommendation"] == to_plain_text(VEN_RAW["rekomendasi"])  # the first stays


async def test_ven_attaches_to_open_level_change_draft(sim, engine, clock):
    await sim.run("level_change", "SMR")  # the VEN fixture is for Semeru
    clock.advance(minutes=10)
    await sim.run("eruption", "SMR", VEN_ID)
    [d] = all_drafts(engine)
    assert d.subtype == "level_change" and d.version == 2
    text = body(d)
    assert "Laporan erupsi berikutnya (1):" in text
    # The VEN's own recommendation differs from the VAR's, so it is quoted word for word.
    assert to_plain_text(VEN_RAW["rekomendasi"]).splitlines()[1] in text


async def test_simulated_and_real_never_share_a_draft(sim, adapter, store, drafts, engine):
    real = real_eruption(adapter, store, drafts, "55555555-0000-4000-8000-000000000001")
    await sim.run("eruption", "SMR", VEN_ID)
    d = all_drafts(engine)
    assert len(d) == 2 and {x.simulated for x in d} == {False, True}
    assert d[0].id == real.id and d[0].version == 1


def test_sent_draft_is_not_reused(adapter, store, drafts, engine):
    a = real_eruption(adapter, store, drafts, "66666666-0000-4000-8000-000000000001")
    with Session(engine) as db:
        row = db.get(Draft, a.id)
        row.status = "sent"
        db.add(row)
        db.commit()
    b = real_eruption(adapter, store, drafts, "66666666-0000-4000-8000-000000000002")
    assert b.id != a.id


def test_other_volcano_gets_its_own_draft(adapter, store, drafts):
    a = real_eruption(adapter, store, drafts, "77777777-0000-4000-8000-000000000001", code="SMR")
    b = real_eruption(adapter, store, drafts, "77777777-0000-4000-8000-000000000002", code="LEW")
    assert a.id != b.id


async def test_level_change_opens_its_own_draft(sim, engine, clock):
    await sim.run("level_change", "KRA")
    clock.advance(seconds=1)  # replays at the same instant would share a sim: key
    await sim.run("level_change", "KRA")
    assert [d.subtype for d in all_drafts(engine)] == ["level_change", "level_change"]


# --- watcher ------------------------------------------------------------------------


def watcher_with(cfg, engine, clock, drafts):
    return Watcher(cfg, make_client(cfg, engine, clock), engine, clock, drafts=drafts)


async def test_watcher_drafts_new_vens(mocked_magma, cfg, engine, clock, drafts):
    w = watcher_with(cfg, engine, clock, drafts)
    first = dict(VEN_RAW, id="88888888-0000-4000-8000-000000000001", code_ga="KRA")
    route = mocked_magma.get(f"{V2}/volcano/ven/filter")
    route.mock(return_value=httpx.Response(200, json={"data": [first], "meta": {"last_page": 1}}))
    await w.poll_eruptions()  # baseline: no events, no drafts
    assert all_drafts(engine) == []
    second = dict(first, id="88888888-0000-4000-8000-000000000002")
    route.mock(return_value=httpx.Response(200, json={"data": [first, second], "meta": {"last_page": 1}}))
    assert await w.poll_eruptions() == 1
    [d] = all_drafts(engine)
    assert d.subject_code == "KRA" and d.simulated is False


async def test_drafting_failure_keeps_the_event(mocked_magma, cfg, engine, clock):
    class Broken:
        def on_event(self, row):
            raise RuntimeError("boom")

    w = watcher_with(cfg, engine, clock, Broken())
    first = dict(VEN_RAW, id="99999999-0000-4000-8000-000000000001", code_ga="KRA")
    second = dict(first, id="99999999-0000-4000-8000-000000000002")
    route = mocked_magma.get(f"{V2}/volcano/ven/filter")
    route.mock(return_value=httpx.Response(200, json={"data": [first], "meta": {"last_page": 1}}))
    await w.poll_eruptions()
    route.mock(return_value=httpx.Response(200, json={"data": [first, second], "meta": {"last_page": 1}}))
    assert await w.poll_eruptions() == 1  # the event is stored
    state = w.job_states()["poll_eruptions"]
    assert state["ok"] is False and "draft for event" in state["error"]


# --- API ------------------------------------------------------------------------------


@pytest.fixture
def api(mocked_magma, cfg):
    with TestClient(create_app(cfg), base_url=TEST_BASE_URL) as c:
        login(c, "koordinator")  # any role can read drafts
        yield c


def test_api_simulate_then_read_draft(api):
    c = api
    login(c, "operator")
    r = c.post("/api/simulation", json={"kind": "eruption", "code": "SMR", "ven_id": VEN_ID})
    assert r.status_code == 201, r.text
    draft_id = r.json()["draft_id"]
    assert draft_id

    login(c, "koordinator")
    [summary] = c.get("/api/drafts").json()
    assert summary["id"] == draft_id and summary["status"] == "draft" and summary["simulated"] is True
    detail = c.get(f"/api/drafts/{draft_id}").json()
    assert detail["event_ids"] == [r.json()["id"]]
    assert detail["locked"]["recommendation"] in detail["body"]
    assert detail["editable"]["pusdalops_contact"] == ""
    assert c.get("/api/drafts", params={"simulated": False}).json() == []
    assert c.get("/api/drafts/9999").status_code == 404
    assert c.get("/api/drafts", params={"status": "bogus"}).status_code == 422


def test_fixture_sanity():
    # The fixtures this file relies on: a VEN with a recommendation and a VAR filter page.
    assert load_fixture("volcano_ven_id__200.json")["data"]["rekomendasi"]
    assert VAR_RAW["laporan_terakhir"]["rekomendasi"]
