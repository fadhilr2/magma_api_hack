"""Phase 8: channel outputs (F5): WhatsApp, social, loudspeaker, print."""

from urllib.parse import unquote

import pytest
from sqlmodel import Session

from app.drafting.builder import DISCLAIMER, SOURCE
from app.drafting.outputs import LINK_PENDING, WA_PREFIX, wa_url
from app.models import Draft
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
from tests.test_receipts import receipts, send
from tests.test_workflow import ERUPTION

AREA = {"province_id": "11", "city_id": "1107", "volcano_codes": ["KRA"],
        "pusdalops_contact": "Pusdalops BPBD, 0812-0000-0000"}
LEVEL3_KRB3 = "Masyarakat di KRB III tidak diizinkan beraktivitas sehari-hari dan perlu bersiap mengungsi."
BNPB_LEVEL3 = "Tidak ada aktivitas di daerah rawan bencana"


def outputs(c, draft_id: int) -> dict:
    r = c.get(f"/api/drafts/{draft_id}/outputs")
    assert r.status_code == 200, r.text
    return r.json()


def all_texts(out: dict) -> list[str]:
    return [w["text"] for w in out["whatsapp"]] + [out["social"]] + [x["text"] for x in out["loudspeaker"]]


@pytest.fixture
def drafted(api):  # noqa: F811
    """Area saved, 2 villages (KRB III, outside), a simulated KRA Level III draft."""
    assert api.put("/api/config/area", json=AREA).status_code == 200
    atas = add_village(api, "Desa Atas", KRB3_LAT, kecamatan="Rajabasa", contact_label="Kasi Trantib")
    kota = add_village(api, "Desa Kota", OUTSIDE_LAT)
    return api, simulate_kra(api), atas, kota


# --- C3/C4 in every output ---------------------------------------------------------------


def test_every_output_carries_attribution_times_and_disclaimer(drafted):
    c, d, _, _ = drafted
    out = outputs(c, d["id"])
    locked = d["locked"]
    assert out["frozen"] is False and len(out["whatsapp"]) == 2 and len(out["loudspeaker"]) == 2
    html = c.get(f"/api/drafts/{d['id']}/print").text
    for text in [*all_texts(out), html]:
        assert SOURCE in text
        assert locked["issued_label"] in text
        assert locked["next_update_label"] in text
        assert DISCLAIMER in text
        assert "SIMULASI - BUKAN KEJADIAN NYATA" in text or "INI SIMULASI" in text
    for text in all_texts(out):
        assert locked["recommendation"] in text  # word for word (C3)
        assert locked["level_label"] in text
        assert "Pusdalops BPBD, 0812-0000-0000" in text


def test_whatsapp_one_per_village_with_its_own_section(drafted):
    c, d, atas, kota = drafted
    out = outputs(c, d["id"])
    by_name = {w["name"]: w for w in out["whatsapp"]}
    assert "*Desa Atas*: KRB III G. Anak Krakatau" in by_name["Desa Atas"]["text"]
    assert LEVEL3_KRB3 in by_name["Desa Atas"]["text"]
    assert "*Desa Kota*: di luar KRB G. Anak Krakatau" in by_name["Desa Kota"]["text"]
    assert "Desa Kota" not in by_name["Desa Atas"]["text"]
    assert by_name["Desa Atas"]["text"].startswith("*SIMULASI - BUKAN KEJADIAN NYATA*")
    for w in out["whatsapp"]:
        assert f"Pesan lengkap & konfirmasi terima: {LINK_PENDING}" in w["text"] and w["link"] is None


def test_social_caption_has_no_village_data(drafted):
    c, d, _, _ = drafted
    social = outputs(c, d["id"])["social"]
    assert "Desa Atas" not in social and "Desa Kota" not in social and "Keterangan istilah" not in social
    assert "Informasi dari BPBD Kabupaten Aceh Barat." in social


def test_loudspeaker_follows_bnpb_standard_text(drafted):
    c, d, _, _ = drafted
    by_name = {x["name"]: x["text"] for x in outputs(c, d["id"])["loudspeaker"]}
    atas, kota = by_name["Desa Atas"], by_name["Desa Kota"]
    assert atas.startswith("PERHATIAN: INI SIMULASI, BUKAN KEJADIAN NYATA.")
    assert ("Di sini BPBD Kabupaten Aceh Barat. Berdasarkan kondisi aktivitas Gunung Anak Krakatau menurut "
            "laporan PVMBG, maka disampaikan kepada masyarakat bahwa situasi gunung api Gunung Anak Krakatau "
            "ditetapkan pada status Level III (Siaga).") in atas
    assert ("Untuk masyarakat di sekitar Desa Atas, yang berada di KRB III Gunung Anak Krakatau, dihimbau: "
            + LEVEL3_KRB3) in atas
    # Outside any KRB: BNPB (2012) Table 4.1 response for the level.
    assert f"Untuk masyarakat di sekitar Desa Kota, dihimbau: {BNPB_LEVEL3}." in kota
    assert "Tunggu informasi lanjutan dari BPBD Kabupaten Aceh Barat dan PVMBG." in kota


def test_eruption_replay_renders_all_four_outputs(api):  # noqa: F811
    """Exit check (outputs part): a replayed eruption."""
    add_village(api, "Desa Kota", OUTSIDE_LAT)
    r = api.post("/api/simulation", json=ERUPTION)
    assert r.status_code == 201, r.text
    d = api.get(f"/api/drafts/{r.json()['draft_id']}").json()
    out = outputs(api, d["id"])
    assert len(out["whatsapp"]) == 1 and out["social"] and len(out["loudspeaker"]) == 1
    assert out["whatsapp"][0]["text"].count("Waktu erupsi: ") == 1
    assert f"Berdasarkan kondisi erupsi Gunung {d['locked']['subject_name']} pada" in out["loudspeaker"][0]["text"]
    html = api.get(f"/api/drafts/{d['id']}/print")
    assert html.status_code == 200 and html.headers["content-type"].startswith("text/html")
    assert "@page { size: A4" in html.text and d["locked"]["title"] in html.text


# --- WhatsApp link ----------------------------------------------------------------------------


def test_wa_url_encodes_everything():
    text = "*Judul* & catatan\nBaris 2: 1+1 = 2 ? #tag /r/abc_DEF-1"
    url = wa_url(text)
    encoded = url[len(WA_PREFIX):]
    assert url.startswith("https://wa.me/?text=")
    assert unquote(encoded) == text
    assert "%0A" in encoded and "%26" in encoded and "%2B" in encoded and "%23" in encoded and "%3F" in encoded
    assert " " not in encoded and "\n" not in encoded and "&" not in encoded


def test_wa_url_round_trips_each_village_text(drafted):
    c, d, _, _ = drafted
    for w in outputs(c, d["id"])["whatsapp"]:
        assert unquote(w["wa_url"][len(WA_PREFIX):]) == w["text"]


def test_after_send_each_text_carries_its_own_link(drafted):
    c, d, atas, kota = drafted
    send(c, d)
    links = {v["name"]: v["link"] for v in receipts(c, d["id"])["villages"]}
    out = outputs(c, d["id"])
    assert out["frozen"] is True
    by_name = {w["name"]: w for w in out["whatsapp"]}
    for name, other in (("Desa Atas", "Desa Kota"), ("Desa Kota", "Desa Atas")):
        w = by_name[name]
        assert f"Pesan lengkap & konfirmasi terima: {links[name]}" in w["text"]
        assert links[other] not in w["text"] and LINK_PENDING not in w["text"]
        assert w["link"] == links[name] and unquote(w["wa_url"][len(WA_PREFIX):]) == w["text"]


# --- frozen at approval ------------------------------------------------------------------------


def approve(c, d: dict) -> None:
    login(c, "operator")
    assert c.post(f"/api/drafts/{d['id']}/submit").status_code == 200
    login(c, "koordinator")
    assert c.post(f"/api/drafts/{d['id']}/approve", json={"version": d["version"]}).status_code == 200
    login(c, "operator")


def test_outputs_frozen_after_approval(drafted):
    c, d, atas, _ = drafted
    approve(c, d)
    before, print_before = outputs(c, d["id"]), c.get(f"/api/drafts/{d['id']}/print").text
    c.put("/api/config/area", json={**AREA, "pusdalops_contact": "Kontak baru"})
    c.put(f"/api/villages/{atas['id']}", json={"name": "Desa Diganti", "lat": OUTSIDE_LAT})
    add_village(c, "Desa Baru", KRB1_LAT)
    assert outputs(c, d["id"]) == before
    assert c.get(f"/api/drafts/{d['id']}/print").text == print_before
    assert before["frozen"] is True


def test_draft_approved_before_phase_8_renders_live(drafted):
    c, d, _, _ = drafted
    approve(c, d)
    with Session(c.app.state.engine) as db:
        row = db.get(Draft, d["id"])
        row.outputs_json = {k: v for k, v in row.outputs_json.items() if k != "outputs"}
        db.add(row)
        db.commit()
    out = outputs(c, d["id"])
    assert len(out["whatsapp"]) == 2 and out["frozen"] is True  # the approved message is frozen


def test_preview_follows_edits_before_approval(drafted):
    c, d, atas, _ = drafted
    r = c.patch(f"/api/drafts/{d['id']}", json={"version": d["version"], "editable": {
        "selected_village_ids": [atas["id"]], "village_notes": {str(atas["id"]): "Titik kumpul: balai desa."},
        "notes": "Jalur evakuasi lewat jalan utama."}})
    assert r.status_code == 200, r.text
    out = outputs(c, d["id"])
    assert [w["name"] for w in out["whatsapp"]] == ["Desa Atas"]
    assert "Catatan BPBD untuk Desa Atas: Titik kumpul: balai desa." in out["whatsapp"][0]["text"]
    assert "Pesan BPBD untuk Desa Atas: Titik kumpul: balai desa." in out["loudspeaker"][0]["text"]
    assert "Jalur evakuasi lewat jalan utama." in out["social"]


# --- print --------------------------------------------------------------------------------------


def test_print_is_escaped_and_lists_villages(api):  # noqa: F811
    add_village(api, "<script>alert(1)</script>", KRB3_LAT, contact_label="Kasi & Sekdes")
    d = simulate_kra(api)
    r = api.get(f"/api/drafts/{d['id']}/print")
    assert "<script>alert(1)</script>" not in r.text and "&lt;script&gt;alert(1)&lt;/script&gt;" in r.text
    assert "<td>KRB III</td>" in r.text and "Kasi &amp; Sekdes" in r.text
    assert "default-src 'none'" in r.headers["content-security-policy"]
    assert "SIMULASI - BUKAN KEJADIAN NYATA" in r.text


def test_outputs_404_and_coordinator_can_read(drafted):
    c, d, _, _ = drafted
    assert c.get("/api/drafts/999/outputs").status_code == 404
    assert c.get("/api/drafts/999/print").status_code == 404
    login(c, "koordinator")
    assert c.get(f"/api/drafts/{d['id']}/outputs").status_code == 200
    c.cookies.clear()
    assert c.get(f"/api/drafts/{d['id']}/print").status_code == 401
