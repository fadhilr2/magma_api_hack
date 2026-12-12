"""Phase 5: approve → send workflow (F5, C5)."""

import sqlite3

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, select

from app.auth.service import CurrentUser
from app.db import create_tables, make_engine
from app.drafting.builder import DraftBuilder
from app.drafting.service import DraftService
from app.main import create_app
from app.models import Draft, DraftEvent, Event
from app.watcher.detect import DetectionStore
from app.workflow.service import Forbidden, WorkflowService
from tests.conftest import TEST_BASE_URL, login
from tests.test_drafting import adapter, mocked_magma, real_eruption  # noqa: F401  (fixtures)
from tests.test_simulation import VEN_ID

ERUPTION = {"kind": "eruption", "code": "SMR", "ven_id": VEN_ID}


@pytest.fixture
def api(mocked_magma, cfg):  # noqa: F811
    with TestClient(create_app(cfg), base_url=TEST_BASE_URL) as c:
        login(c, "operator")
        yield c


def as_(c, role: str):
    login(c, "operator" if role == "operator" else "koordinator")
    return c


def simulate(c, body=ERUPTION) -> dict:
    as_(c, "operator")
    r = c.post("/api/simulation", json=body)
    assert r.status_code == 201, r.text
    return c.get(f"/api/drafts/{r.json()['draft_id']}").json()


def act(c, draft_id: int, action: str, **body):
    return c.post(f"/api/drafts/{draft_id}/{action}", json=body or None)


def edit(c, d: dict, **fields):
    return c.patch(f"/api/drafts/{d['id']}", json={"version": d["version"], "editable": fields})


# --- the full flow (exit check) ------------------------------------------------------


def test_full_flow_with_return_and_log(api):
    c = api
    d = simulate(c)
    assert d["status"] == "draft" and d["version"] == 1

    r = act(c, d["id"], "submit")
    assert r.status_code == 200 and r.json()["status"] == "submitted"

    as_(c, "coordinator")
    r = act(c, d["id"], "return", note="Lengkapi kontak Pusdalops.")
    assert r.status_code == 200 and r.json()["status"] == "returned"

    as_(c, "operator")
    d = c.get(f"/api/drafts/{d['id']}").json()
    r = edit(c, d, pusdalops_contact="Pusdalops BPBD Kab. Contoh, 0812-0000-0000")
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["version"] == 2 and d["status"] == "returned"
    assert "Kontak Pusdalops: Pusdalops BPBD Kab. Contoh, 0812-0000-0000" in d["body"]
    assert act(c, d["id"], "submit").json()["status"] == "submitted"

    as_(c, "coordinator")
    reviewed = c.get(f"/api/drafts/{d['id']}").json()
    r = act(c, d["id"], "approve", version=reviewed["version"])
    assert r.status_code == 200, r.text
    approved = r.json()
    assert approved["status"] == "approved" and approved["approved_by"] == "koordinator"
    assert approved["approved_version"] == 2 and approved["body_frozen"] is True
    assert approved["body"] == reviewed["body"]  # exactly what the coordinator read

    as_(c, "operator")
    sent = act(c, d["id"], "send").json()
    assert sent["status"] == "sent" and sent["sent_by"] == "operator" and sent["body"] == reviewed["body"]

    steps = [(x["action"], x["user"], x["from_status"], x["to_status"]) for x in sent["log"]]
    assert steps == [
        ("created", "system", None, "draft"),
        ("submit", "operator", "draft", "submitted"),
        ("return", "koordinator", "submitted", "returned"),
        ("edit", "operator", "returned", "returned"),
        ("submit", "operator", "returned", "submitted"),
        ("approve", "koordinator", "submitted", "approved"),
        ("send", "operator", "approved", "sent"),
    ]
    assert sent["log"][2]["note"] == "Lengkapi kontak Pusdalops."


# --- roles -------------------------------------------------------------------------------


def test_operator_cannot_approve_or_return(api):
    c = api
    d = simulate(c)
    act(c, d["id"], "submit")
    assert act(c, d["id"], "approve", version=d["version"]).status_code == 403
    assert act(c, d["id"], "return", note="x").status_code == 403


def test_coordinator_cannot_edit_submit_send_or_rebuild(api):
    c = api
    d = simulate(c)
    as_(c, "coordinator")
    assert edit(c, d, notes="x").status_code == 403
    for action in ("submit", "send", "rebuild"):
        assert act(c, d["id"], action).status_code == 403, action


def test_service_rechecks_roles(engine, cfg, clock, adapter):  # noqa: F811
    store = DetectionStore(engine, clock)
    drafts = DraftService(engine, DraftBuilder(cfg, clock), clock)
    d = real_eruption(adapter, store, drafts, "aaaaaaaa-0000-4000-8000-000000000001")
    wf = WorkflowService(engine, DraftBuilder(cfg, clock), adapter, store, clock)
    coordinator = CurrentUser(id=2, username="koordinator", display_name="K", role="coordinator")
    with pytest.raises(Forbidden):
        wf.submit(d.id, coordinator)


# --- edits and locked fields (C3) -------------------------------------------------------


def test_locked_fields_cannot_be_patched(api):
    c = api
    d = simulate(c)
    for bad in ({"recommendation": "x"}, {"level_label": "Level IV (Awas)"}, {"locked": {}}):
        r = c.patch(f"/api/drafts/{d['id']}", json={"version": d["version"], "editable": bad})
        assert r.status_code == 422, bad
    r = c.patch(f"/api/drafts/{d['id']}", json={"version": d["version"], "editable": {}, "locked": {"x": 1}})
    assert r.status_code == 422
    after = c.get(f"/api/drafts/{d['id']}").json()
    assert after["locked"] == d["locked"] and after["version"] == d["version"]


def test_edit_only_while_draft_or_returned(api):
    c = api
    d = simulate(c)
    act(c, d["id"], "submit")
    d = c.get(f"/api/drafts/{d['id']}").json()
    r = edit(c, d, notes="terlambat")
    assert r.status_code == 409 and "submitted" in r.json()["detail"]


def test_stale_version_edit_is_refused(api):
    c = api
    d = simulate(c)
    assert edit(c, d, notes="pertama").status_code == 200
    r = edit(c, d, notes="kedua, dari versi lama")
    assert r.status_code == 409 and "version 2" in r.json()["detail"]
    assert c.get(f"/api/drafts/{d['id']}").json()["editable"]["notes"] == "pertama"


def test_edit_limits(api):
    c = api
    d = simulate(c)
    assert edit(c, d, notes="x" * 2001).status_code == 422
    assert edit(c, d, pusdalops_contact="x" * 201).status_code == 422


# --- approval and sending -----------------------------------------------------------------


def test_approving_an_older_version_is_refused(api):
    c = api
    d = simulate(c)
    d = edit(c, d, notes="catatan").json()  # version 2
    act(c, d["id"], "submit")
    as_(c, "coordinator")
    r = act(c, d["id"], "approve", version=1)
    assert r.status_code == 409
    assert c.get(f"/api/drafts/{d['id']}").json()["status"] == "submitted"


def test_return_needs_a_note(api):
    c = api
    d = simulate(c)
    act(c, d["id"], "submit")
    as_(c, "coordinator")
    assert act(c, d["id"], "return", note="").status_code == 422
    assert c.post(f"/api/drafts/{d['id']}/return", json={}).status_code == 422


def test_send_needs_approval(api):
    c = api
    d = simulate(c)
    assert act(c, d["id"], "send").status_code == 409
    act(c, d["id"], "submit")
    assert act(c, d["id"], "send").status_code == 409


def test_nothing_advances_on_its_own(api):
    c = api
    simulate(c)
    simulate(c, {"kind": "level_change", "code": "KRA"})
    assert {d["status"] for d in c.get("/api/drafts").json()} == {"draft"}


def test_unknown_draft_is_404(api):
    c = api
    assert act(c, 9999, "submit").status_code == 404


# --- rebuild ----------------------------------------------------------------------------------


def test_rebuild_returns_to_draft_with_fresh_event(api):
    c = api
    d = simulate(c)
    act(c, d["id"], "submit")
    r = act(c, d["id"], "rebuild")
    assert r.status_code == 200, r.text
    rebuilt = r.json()
    assert rebuilt["status"] == "draft" and rebuilt["version"] == d["version"] + 1
    assert len(rebuilt["event_ids"]) == 2 and rebuilt["log"][-1]["action"] == "rebuild"
    assert rebuilt["locked"]["simulated"] is True and rebuilt["body"].count("SIMULASI - BUKAN") == 2
    with Session(c.app.state.engine) as db:
        ev = db.get(Event, rebuilt["event_ids"][-1])
        assert ev.dedupe_key.startswith(f"rebuild:{d['id']}:") and ev.simulated is True


def test_rebuild_clears_approval(api):
    c = api
    d = simulate(c)
    act(c, d["id"], "submit")
    as_(c, "coordinator")
    act(c, d["id"], "approve", version=d["version"])
    as_(c, "operator")
    rebuilt = act(c, d["id"], "rebuild").json()
    assert rebuilt["status"] == "draft" and rebuilt["approved_version"] is None
    assert rebuilt["body_frozen"] is False
    with Session(c.app.state.engine) as db:
        assert db.get(Draft, d["id"]).outputs_json is None


# --- new data while a draft is under review ---------------------------------------------


def _set_status(engine, draft_id, status):
    with Session(engine) as db:
        row = db.get(Draft, draft_id)
        row.status = status
        db.add(row)
        db.commit()


def test_ven_for_submitted_draft_opens_new_draft_with_note(adapter, cfg, engine, clock):  # noqa: F811
    store = DetectionStore(engine, clock)
    drafts = DraftService(engine, DraftBuilder(cfg, clock), clock)
    a = real_eruption(adapter, store, drafts, "bbbbbbbb-0000-4000-8000-000000000001")
    _set_status(engine, a.id, "submitted")
    b = real_eruption(adapter, store, drafts, "bbbbbbbb-0000-4000-8000-000000000002")
    assert b.id != a.id
    with Session(engine) as db:
        old = db.get(Draft, a.id)
        assert old.version == 1 and old.new_data_note == f"Data baru tersedia: draf #{b.id}"
        assert len(db.exec(select(DraftEvent).where(DraftEvent.draft_id == a.id)).all()) == 1


def test_ven_for_returned_draft_still_attaches(adapter, cfg, engine, clock):  # noqa: F811
    store = DetectionStore(engine, clock)
    drafts = DraftService(engine, DraftBuilder(cfg, clock), clock)
    a = real_eruption(adapter, store, drafts, "cccccccc-0000-4000-8000-000000000001")
    _set_status(engine, a.id, "returned")
    b = real_eruption(adapter, store, drafts, "cccccccc-0000-4000-8000-000000000002")
    assert b.id == a.id and b.version == 2


# --- schema step: existing databases keep their data ------------------------------------


def test_missing_columns_are_added_to_an_existing_table(settings):
    db_file = settings.database_file
    db_file.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(db_file)
    con.execute("CREATE TABLE draft (id INTEGER PRIMARY KEY, event_id INTEGER NOT NULL, subject_code VARCHAR, "
                "hazard VARCHAR NOT NULL, subtype VARCHAR NOT NULL, simulated BOOLEAN NOT NULL, "
                "status VARCHAR NOT NULL, version INTEGER NOT NULL, locked_json JSON NOT NULL, "
                "editable_json JSON NOT NULL, outputs_json JSON, created_at DATETIME NOT NULL, "
                "updated_at DATETIME NOT NULL)")
    con.execute("INSERT INTO draft VALUES (1, 1, 'KAR', 'volcano', 'eruption', 0, 'draft', 1, '{}', '{}', "
                "NULL, '2026-12-12 00:00:00', '2026-12-12 00:00:00')")
    con.commit()
    con.close()

    engine = make_engine(settings)
    create_tables(engine)
    with Session(engine) as db:
        row = db.get(Draft, 1)
        assert row.subject_code == "KAR" and row.new_data_note is None and row.approved_version is None
    create_tables(engine)  # a second start adds nothing and fails on nothing
    engine.dispose()
