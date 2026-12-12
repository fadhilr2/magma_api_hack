"""Phase 2 (F1 volcano): adapter, detection and watcher jobs. MAGMA mocked with respx."""

import copy
from datetime import UTC, datetime

import httpx
import pytest
import respx
from sqlmodel import Session, select

from app.hazards.text import to_plain_text
from app.hazards.volcano import VolcanoAdapter
from app.magma.ratelimit import SOFT_CAP
from app.models import Event, MagmaUsage
from app.watcher.detect import level_key
from app.watcher.jobs import JOB_ERUPTIONS, JOB_LEVELS, Watcher
from tests.conftest import BASE, LOGIN_URL, load_fixture, login_ok, make_client

V2 = f"{BASE}/api/v2"
VOLCANOES = load_fixture("volcano_list__200.json")
STATUS_DATE = load_fixture("volcano_list_status_date__200.json")
VAR_KRA = load_fixture("volcano_var_code__200.json")
VAR_FILTER = load_fixture("volcano_var_filter__200.json")
VEN_FILTER = load_fixture("volcano_ven_filter__200.json")
VEN_ONE = load_fixture("volcano_ven_id__200.json")


def volcanoes(**levels):
    """volcano/list with some levels changed: volcanoes(KRA=(2, "2026-12-07"))."""
    rows = copy.deepcopy(VOLCANOES)
    for row in rows:
        if row["ga_code"] in levels:
            level, since = levels[row["ga_code"]]
            row["ga_status"] = level
            row["since"]["date"] = since
    return rows


def ven_page(items):
    page = copy.deepcopy(VEN_FILTER)
    page["data"] = items
    page["meta"]["last_page"] = 1
    return page


def words(text):
    return " ".join((text or "").split())


@pytest.fixture
def mocked():
    with respx.mock(assert_all_called=False) as r:
        r.post(LOGIN_URL).mock(return_value=login_ok())
        r.get(f"{V2}/volcano/list/status-date").mock(return_value=httpx.Response(200, json=STATUS_DATE))
        r.get(f"{V2}/volcano/var/KRA").mock(return_value=httpx.Response(200, json=VAR_KRA))
        yield r


@pytest.fixture
def watcher(cfg, engine, clock):
    return Watcher(cfg, make_client(cfg, engine, clock), engine, clock)


def events(engine):
    with Session(engine) as s:
        return s.exec(select(Event).order_by(Event.id)).all()


# --- text ------------------------------------------------------------------


def test_plain_text_keeps_lines_and_decodes_entities():
    html = "<p>Rekomendasi:</p><ol><li>Satu</li><li>Dua &amp; tiga</li></ol>Suhu 28&deg;C<br>akhir"
    assert to_plain_text(html) == "Rekomendasi:\n\nSatu\nDua & tiga\nSuhu 28°C\nakhir"
    assert to_plain_text(None) is None


# --- adapter ---------------------------------------------------------------


async def test_level_change_event_uses_magma_label_and_var(mocked, cfg, engine, clock):
    adapter = VolcanoAdapter(make_client(cfg, engine, clock), clock)
    row = next(r for r in VOLCANOES if r["ga_code"] == "KRA")
    ev = await adapter.level_change_event(row, previous={"level": 2, "since": "2026-07-01"})

    report = VAR_KRA["data"][0]["laporan_terakhir"]
    assert ev.level_label == "Level III (Siaga)"  # from status-date text, not built from 3
    assert words(ev.recommendation) == words(report["rekomendasi"])  # verbatim
    assert ev.dedupe_key == "volcano-level:KRA:3:2026-07-15"
    assert ev.flags["direction"] == "up" and ev.flags["previous_level"] == 2
    assert "var_outdated" not in ev.flags
    assert ev.occurred_at_utc == datetime(2026, 7, 14, 17, 0, tzinfo=UTC)  # local midnight WIB
    assert ev.source_url == VAR_KRA["data"][0]["share"]["url"]
    assert ev.raw["volcano"] == row


async def test_var_older_than_level_change_is_flagged(mocked, cfg, engine, clock):
    adapter = VolcanoAdapter(make_client(cfg, engine, clock), clock)
    row = volcanoes(KRA=(3, "2026-12-07"))
    ev = await adapter.level_change_event(next(r for r in row if r["ga_code"] == "KRA"))
    assert ev.flags["var_outdated"] is True


async def test_event_still_created_when_var_unavailable(cfg, engine, clock):
    with respx.mock(assert_all_called=False) as r:
        r.post(LOGIN_URL).mock(return_value=login_ok())
        r.get(f"{V2}/volcano/list/status-date").mock(return_value=httpx.Response(200, json=STATUS_DATE))
        r.get(f"{V2}/volcano/var/KRA").mock(return_value=httpx.Response(503))
        adapter = VolcanoAdapter(make_client(cfg, engine, clock), clock)
        ev = await adapter.level_change_event(next(r for r in VOLCANOES if r["ga_code"] == "KRA"))
    assert ev.flags["var_missing"] is True
    assert ev.recommendation is None
    assert ev.level_label == "Level III (Siaga)"


async def test_eruption_event_from_ven_detail(cfg, engine, clock):
    item = VEN_ONE["data"]
    with respx.mock() as r:
        r.post(LOGIN_URL).mock(return_value=login_ok())
        r.get(f"{V2}/volcano/ven/{item['id']}").mock(return_value=httpx.Response(200, json=VEN_ONE))
        adapter = VolcanoAdapter(make_client(cfg, engine, clock), clock)
        ev = adapter.eruption_event(await adapter.ven(item["id"]))  # unwraps {success, data}
    assert ev.dedupe_key == f"ven:{item['id']}"
    assert ev.occurred_at_utc == datetime(2026, 7, 14, 13, 15, tzinfo=UTC)
    assert ev.local_time_label == "14 Jul 2026 20:15 WIB"
    assert ev.level_label == "Level III (Siaga)"
    assert words(ev.recommendation) == words(item["rekomendasi"])
    assert ev.subject_code == "SMR"


async def test_var_on_reads_flat_pagination(cfg, engine, clock):
    with respx.mock() as r:
        r.post(LOGIN_URL).mock(return_value=login_ok())
        route = r.get(f"{V2}/volcano/var/filter").mock(return_value=httpx.Response(200, json=VAR_FILTER))
        adapter = VolcanoAdapter(make_client(cfg, engine, clock), clock)
        var = await adapter.var_on("KRA", "2026-07-14")
    assert var["laporan_terakhir"]["tanggal"] == "2026-07-14"
    params = route.calls[0].request.url.params
    assert params["code"] == "KRA" and params["start_date"] == params["end_date"] == "2026-07-14"


async def test_var_on_today_skips_the_filter(cfg, engine, clock):
    # MAGMA answers 422 "Date must be before today" for today's date.
    with respx.mock(assert_all_called=False) as r:
        r.post(LOGIN_URL).mock(return_value=login_ok())
        route = r.get(f"{V2}/volcano/var/filter").mock(return_value=httpx.Response(200, json=VAR_FILTER))
        adapter = VolcanoAdapter(make_client(cfg, engine, clock), clock)
        assert await adapter.var_on("KRA", clock().date().isoformat()) is None
    assert route.call_count == 0


# --- level detection -------------------------------------------------------


async def test_first_run_seeds_baseline_without_events(mocked, watcher, engine):
    mocked.get(f"{V2}/volcano/list").mock(return_value=httpx.Response(200, json=VOLCANOES))
    assert await watcher.poll_volcano_levels() == 0
    assert "baseline seeded for KRA" in watcher.job_states()[JOB_LEVELS]["note"]
    assert await watcher.poll_volcano_levels() == 0
    assert events(engine) == []
    assert watcher.store.get(level_key("KRA")) == {"level": 3, "since": "2026-07-15"}


async def test_level_change_creates_one_event_then_none(mocked, watcher, engine):
    vlist = mocked.get(f"{V2}/volcano/list")
    vlist.mock(return_value=httpx.Response(200, json=volcanoes(KRA=(2, "2026-07-01"))))
    await watcher.poll_volcano_levels()  # baseline: level 2
    vlist.mock(return_value=httpx.Response(200, json=VOLCANOES))  # now level 3
    assert await watcher.poll_volcano_levels() == 1
    assert await watcher.poll_volcano_levels() == 0
    (ev,) = events(engine)
    assert ev.subtype == "level_change" and ev.subject_code == "KRA" and not ev.simulated
    assert ev.payload["flags"]["direction"] == "up"
    assert ev.payload["level_label"] == "Level III (Siaga)"
    assert ev.raw_json["volcano"]["ga_status"] == 3


async def test_level_decrease_is_also_an_event(mocked, watcher, engine):
    vlist = mocked.get(f"{V2}/volcano/list")
    vlist.mock(return_value=httpx.Response(200, json=VOLCANOES))
    await watcher.poll_volcano_levels()
    vlist.mock(return_value=httpx.Response(200, json=volcanoes(KRA=(2, "2026-12-10"))))
    assert await watcher.poll_volcano_levels() == 1
    assert events(engine)[0].payload["flags"]["direction"] == "down"


async def test_unwatched_volcano_changes_are_ignored(mocked, watcher, engine):
    vlist = mocked.get(f"{V2}/volcano/list")
    vlist.mock(return_value=httpx.Response(200, json=VOLCANOES))
    await watcher.poll_volcano_levels()
    vlist.mock(return_value=httpx.Response(200, json=volcanoes(SMR=(4, "2026-12-10"))))
    assert await watcher.poll_volcano_levels() == 0


async def test_stale_list_is_not_used_for_detection(mocked, watcher, engine, clock):
    vlist = mocked.get(f"{V2}/volcano/list")
    vlist.mock(return_value=httpx.Response(200, json=volcanoes(KRA=(2, "2026-07-01"))))
    await watcher.poll_volcano_levels()
    vlist.mock(return_value=httpx.Response(503))
    clock.advance(minutes=2)
    assert await watcher.poll_volcano_levels() == 0
    state = watcher.job_states()[JOB_LEVELS]
    assert state["ok"] is False and "stale" in state["error"]
    assert watcher.store.get(level_key("KRA"))["level"] == 2  # baseline untouched


async def test_job_records_magma_errors_instead_of_raising(cfg, engine, clock):
    with respx.mock() as r:
        r.post(LOGIN_URL).mock(return_value=httpx.Response(401, json={"message": "Invalid app_id or secret_key"}))
        w = Watcher(cfg, make_client(cfg, engine, clock), engine, clock)
        assert await w.poll_volcano_levels() == 0
        assert await w.poll_eruptions() == 0
    states = w.job_states()
    assert states[JOB_LEVELS]["ok"] is False and "MagmaAuthError" in states[JOB_LEVELS]["error"]
    assert states[JOB_ERUPTIONS]["ok"] is False and "KRA" in states[JOB_ERUPTIONS]["error"]


async def test_soft_cap_skips_every_other_run(mocked, watcher, engine):
    route = mocked.get(f"{V2}/volcano/list").mock(return_value=httpx.Response(200, json=VOLCANOES))
    with Session(engine) as s:
        s.add(MagmaUsage(utc_day="2026-12-11", count=SOFT_CAP))
        s.commit()
    await watcher.poll_volcano_levels()
    await watcher.poll_volcano_levels()
    assert watcher.job_states()[JOB_LEVELS]["skipped"] is True
    await watcher.poll_volcano_levels()
    assert route.call_count == 2


# --- eruption detection ----------------------------------------------------


async def test_vens_present_at_first_run_are_not_events(mocked, watcher, engine):
    route = mocked.get(f"{V2}/volcano/ven/filter").mock(
        return_value=httpx.Response(200, json=ven_page(VEN_FILTER["data"])))
    assert await watcher.poll_eruptions() == 0
    assert events(engine) == []
    params = route.calls[0].request.url.params
    assert params["code"] == "KRA"
    # UTC yesterday; no end_date, since MAGMA answers 422 for any date that isn't before today
    assert params["start_date"] == "2026-12-10" and "end_date" not in params


async def test_new_ven_creates_one_event(mocked, watcher, engine):
    old = VEN_FILTER["data"][:3]
    new = copy.deepcopy(VEN_FILTER["data"][3])
    new["id"] = "00000000-0000-4000-8000-000000000001"
    route = mocked.get(f"{V2}/volcano/ven/filter")
    route.mock(return_value=httpx.Response(200, json=ven_page(old)))
    await watcher.poll_eruptions()
    route.mock(return_value=httpx.Response(200, json=ven_page([new, *old])))
    assert await watcher.poll_eruptions() == 1
    assert await watcher.poll_eruptions() == 0  # same VEN again
    (ev,) = events(engine)
    assert ev.dedupe_key == f"ven:{new['id']}" and ev.subtype == "eruption"
    assert ev.payload["level_label"] == new["tingkat_aktivitas"]


async def test_ven_pages_are_followed(mocked, watcher):
    first = ven_page(VEN_FILTER["data"][:2])
    first["meta"]["last_page"] = 2
    route = mocked.get(f"{V2}/volcano/ven/filter").mock(side_effect=[
        httpx.Response(200, json=first), httpx.Response(200, json=ven_page(VEN_FILTER["data"][2:4]))])
    await watcher.poll_eruptions()
    assert route.call_count == 2
    assert len(watcher.store.get("ven-baseline:KRA")) == 4


def test_register_jobs_adds_both_polls(watcher):
    from apscheduler.schedulers.asyncio import AsyncIOScheduler

    from app.watcher.jobs import register_jobs

    scheduler = AsyncIOScheduler()
    register_jobs(scheduler, watcher)
    jobs = {j.id: j for j in scheduler.get_jobs()}
    intervals = {k: j.trigger.interval.total_seconds() for k, j in jobs.items()}
    assert intervals == {JOB_LEVELS: 120, JOB_ERUPTIONS: 120, "poll_highlights": 300,
                         "sweep_ground_movement": 1800, "sweep_earthquakes": 1800, "recheck_pending": 900}
