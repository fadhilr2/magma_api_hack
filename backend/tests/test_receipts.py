"""Phase 7: per-village links and the receipt tracker (F6)."""

import re

import pytest
from sqlmodel import Session, select

from app.models import Dissemination
from app.public.routes import POST_LIMIT, RateLimiter
from tests.conftest import login
from tests.test_localise import (  # noqa: F401  (fixtures)
    KRB1_LAT,
    KRB3_LAT,
    OUTSIDE_LAT,
    add_village,
    api,
    mocked_magma,
    simulate_kra,
)

CSRF_RE = re.compile(r'name="csrf" value="([0-9a-f]{64})"')


def send(c, d: dict) -> dict:
    """submit → approve (koordinator) → send; returns the sent draft. Leaves the operator logged in."""
    login(c, "operator")
    assert c.post(f"/api/drafts/{d['id']}/submit").status_code == 200
    login(c, "koordinator")
    r = c.post(f"/api/drafts/{d['id']}/approve", json={"version": d["version"]})
    assert r.status_code == 200, r.text
    login(c, "operator")
    r = c.post(f"/api/drafts/{d['id']}/send")
    assert r.status_code == 200, r.text
    return r.json()


def three_villages(c) -> dict[str, dict]:
    return {v["name"]: v for v in (add_village(c, "Desa Atas", KRB3_LAT, contact_label="Kasi Trantib"),
                                   add_village(c, "Desa Bawah", KRB1_LAT),
                                   add_village(c, "Desa Kota", OUTSIDE_LAT))}


def receipts(c, draft_id: int) -> dict:
    r = c.get(f"/api/drafts/{draft_id}/receipts")
    assert r.status_code == 200, r.text
    return r.json()


def path_of(link: str) -> str:
    return link[link.index("/r/"):]


def csrf_of(html: str) -> str:
    m = CSRF_RE.search(html)
    assert m, "no CSRF field in the page"
    return m.group(1)


def confirm(c, path: str, note: str = "", csrf: str | None = None):
    if csrf is None:
        csrf = csrf_of(c.get(path).text)
    return c.post(path, data={"csrf": csrf, "note": note})


def rows(c, draft_id: int) -> list[Dissemination]:
    with Session(c.app.state.engine) as db:
        return list(db.exec(select(Dissemination).where(Dissemination.draft_id == draft_id)).all())


@pytest.fixture
def sent(api):  # noqa: F811
    """A simulated draft sent to 3 villages: (client, sent draft, receipts, villages by name)."""
    villages = three_villages(api)
    d = send(api, simulate_kra(api))
    return api, d, receipts(api, d["id"]), villages


def link_for(rec: dict, name: str) -> str:
    return path_of(next(v["link"] for v in rec["villages"] if v["name"] == name))


# --- exit check ------------------------------------------------------------------------------


def test_sent_to_three_villages_one_confirms(sent):
    c, d, rec, _ = sent
    assert d["status"] == "sent" and d["receipts_summary"] == {"total": 3, "opened": 0, "confirmed": 0}
    assert rec["total"] == 3 and rec["confirmed"] == 0
    links = [v["link"] for v in rec["villages"]]
    assert len(set(links)) == 3 and all(link.startswith("http://localhost:8000/r/") for link in links)
    assert d["log"][-1]["note"] == "3 tautan desa"

    page = c.get(link_for(rec, "Desa Atas"))
    assert page.status_code == 200 and "Diterima" in page.text
    r = confirm(c, link_for(rec, "Desa Atas"), note="Sudah diumumkan di masjid.")
    assert r.status_code == 200 and "Terima kasih, penerimaan pesan sudah dikonfirmasi." in r.text

    rec = receipts(c, d["id"])
    assert (rec["total"], rec["opened"], rec["confirmed"]) == (3, 1, 1)
    assert [v["name"] for v in rec["villages"]][-1] == "Desa Atas"  # unconfirmed first
    atas = rec["villages"][-1]
    assert atas["confirmer_note"] == "Sudah diumumkan di masjid." and atas["confirmed_at"]
    assert all(v["confirmed_at"] is None for v in rec["villages"][:2])
    assert c.get(f"/api/drafts/{d['id']}").json()["receipts_summary"]["confirmed"] == 1


# --- the village page ------------------------------------------------------------------------------


def test_page_shows_only_its_own_village(sent):
    c, _, rec, _ = sent
    c.cookies.clear()  # a village has no login
    html = c.get(link_for(rec, "Desa Atas")).text
    assert "Pesan BPBD untuk Desa Atas" in html
    assert "Desa/kelurahan (1):" in html and "KRB III G. Anak Krakatau" in html
    assert "Desa Bawah" not in html and "Desa Kota" not in html
    assert "- KRB III:" in html and "- KRB I:" not in html  # glossary: its own zone only
    assert "SIMULASI - BUKAN KEJADIAN NYATA" in html
    assert "bukan kanal peringatan resmi PVMBG" in html  # disclaimer
    assert "<script" not in html.lower()


def test_page_headers(sent):
    c, _, rec, _ = sent
    r = c.get(link_for(rec, "Desa Atas"))
    assert r.headers["cache-control"] == "no-store"
    assert r.headers["referrer-policy"] == "no-referrer"
    assert "noindex" in r.headers["x-robots-tag"]


def test_opening_is_recorded_once(sent):
    c, d, rec, _ = sent
    path = link_for(rec, "Desa Bawah")
    c.get(path)
    first = receipts(c, d["id"])
    c.get(path)
    again = receipts(c, d["id"])
    bawah = [v for v in first["villages"] if v["name"] == "Desa Bawah"][0]
    assert bawah["opened_at"] and first["opened"] == 1
    assert [v["opened_at"] for v in again["villages"]] == [v["opened_at"] for v in first["villages"]]


def test_second_confirm_changes_nothing(sent):
    c, d, rec, _ = sent
    path = link_for(rec, "Desa Atas")
    token = csrf_of(c.get(path).text)
    confirm(c, path, note="Pertama", csrf=token)
    before = [(r.confirmed_at, r.confirmer_note) for r in rows(c, d["id"])]

    r = confirm(c, path, note="Kedua", csrf=token)
    assert r.status_code == 200
    assert "Sudah dikonfirmasi sebelumnya; tidak ada yang diubah." in r.text
    assert "Sudah dikonfirmasi pada" in r.text and 'name="csrf"' not in r.text  # no second button
    assert [(r.confirmed_at, r.confirmer_note) for r in rows(c, d["id"])] == before
    assert "Sudah dikonfirmasi pada" in c.get(path).text


def test_unknown_code_is_404(sent):
    c, _, _, _ = sent
    for path in ("/r/AAAAAAAAAAA", "/r/x", "/r/" + "a" * 40, "/r/bad%20code!"):
        assert c.get(path).status_code == 404, path
        assert c.post(path, data={"csrf": "0" * 64}).status_code == 404, path
    assert "Tautan tidak ditemukan" in c.get("/r/AAAAAAAAAAA").text


@pytest.mark.parametrize("csrf", ["", "0" * 64, "not-a-token"])
def test_bad_csrf_is_rejected(sent, csrf):
    c, d, rec, _ = sent
    path = link_for(rec, "Desa Atas")
    r = c.post(path, data={"csrf": csrf, "note": "x"})
    assert r.status_code == 403 and "Formulir tidak sah" in r.text
    assert all(r.confirmed_at is None for r in rows(c, d["id"]))


def test_csrf_token_is_tied_to_its_code(sent):
    c, d, rec, _ = sent
    other_token = csrf_of(c.get(link_for(rec, "Desa Bawah")).text)
    assert confirm(c, link_for(rec, "Desa Atas"), csrf=other_token).status_code == 403


def test_post_rate_limit_per_ip(sent):
    c, _, rec, _ = sent
    t = [0.0]
    c.app.state.receipt_limiter = RateLimiter(now=lambda: t[0])
    path = link_for(rec, "Desa Kota")
    codes = [c.post(path, data={"csrf": "0" * 64}).status_code for _ in range(POST_LIMIT + 1)]
    assert codes[:POST_LIMIT] == [403] * POST_LIMIT and codes[-1] == 429
    t[0] += 61  # the window has passed
    assert c.post(path, data={"csrf": "0" * 64}).status_code == 403


def test_html_is_escaped(api):  # noqa: F811
    add_village(api, "<script>alert(1)</script>", KRB3_LAT)
    d = send(api, simulate_kra(api))
    path = path_of(receipts(api, d["id"])["villages"][0]["link"])
    confirm(api, path, note="<b>tebal</b>")
    html = api.get(path).text
    assert "<script>alert(1)</script>" not in html and "&lt;script&gt;alert(1)&lt;/script&gt;" in html
    assert receipts(api, d["id"])["villages"][0]["confirmer_note"] == "<b>tebal</b>"  # stored as typed


def test_page_is_frozen_after_send(sent):
    c, _, rec, villages = sent
    path = link_for(rec, "Desa Atas")
    before = c.get(path).text
    c.put(f"/api/villages/{villages['Desa Atas']['id']}", json={"name": "Desa Diganti", "lat": OUTSIDE_LAT})
    c.delete(f"/api/villages/{villages['Desa Atas']['id']}")
    assert c.get(path).text == before


def test_only_selected_villages_get_links(api):  # noqa: F811
    v = three_villages(api)
    d = simulate_kra(api)
    d = api.patch(f"/api/drafts/{d['id']}", json={"version": d["version"], "editable": {
        "selected_village_ids": [v["Desa Atas"]["id"], v["Desa Kota"]["id"]]}}).json()
    rec = receipts(api, send(api, d)["id"])
    assert sorted(x["name"] for x in rec["villages"]) == ["Desa Atas", "Desa Kota"]


def test_send_with_no_villages(api):  # noqa: F811
    d = send(api, simulate_kra(api))
    rec = receipts(api, d["id"])
    assert rec["total"] == 0 and rec["villages"] == [] and d["log"][-1]["note"] == "0 tautan desa"


def test_draft_approved_before_phase_7_still_sends(api):  # noqa: F811
    """Its frozen output has no village bodies; they are rendered at send."""
    from app.models import Draft

    three_villages(api)
    d = simulate_kra(api)
    login(api, "operator")
    api.post(f"/api/drafts/{d['id']}/submit")
    login(api, "koordinator")
    api.post(f"/api/drafts/{d['id']}/approve", json={"version": d["version"]})
    with Session(api.app.state.engine) as db:
        row = db.get(Draft, d["id"])
        row.outputs_json = {k: v for k, v in row.outputs_json.items() if k != "village_bodies"}
        db.add(row)
        db.commit()
    login(api, "operator")
    assert api.post(f"/api/drafts/{d['id']}/send").status_code == 200
    rec = receipts(api, d["id"])
    assert rec["total"] == 3
    assert "Desa/kelurahan (1):" in api.get(link_for(rec, "Desa Bawah")).text


def test_coordinator_reads_receipts_and_unsent_draft_has_none(sent):
    c, d, _, _ = sent
    login(c, "koordinator")
    assert receipts(c, d["id"])["total"] == 3
    assert c.get("/api/drafts/999/receipts").status_code == 404
    login(c, "operator")
    fresh = simulate_kra(c)
    assert fresh["receipts_summary"] is None and receipts(c, fresh["id"])["total"] == 0
    c.cookies.clear()
    assert c.get(f"/api/drafts/{d['id']}/receipts").status_code == 401  # the API still needs a login
