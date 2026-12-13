"""Phase 6: area setup (B5) and village localisation (F4)."""

import copy

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session

from app.drafting.builder import DraftBuilder, same_volcano, village_section
from app.localise.area import province_ids_for, watched_codes
from app.localise.service import parse_zones
from app.main import create_app
from app.models import AreaConfig
from app.timeutil import utcnow
from app.watcher.jobs import Watcher
from tests.conftest import BASE, TEST_BASE_URL, load_fixture, login
from tests.test_drafting import mocked_magma  # noqa: F401  (fixture)
from tests.test_simulation import V2

MY_LOCATION_URL = f"{BASE}/api/public/geohazard/my-location"
MY_LOCATION = load_fixture("public_geohazard_my_location__200.json")
PROVINCES = load_fixture("area_provinces__200.json")
CITIES = load_fixture("area_provinces_id_cities__200.json")  # province 11 (Aceh)

# Test points (lat → zones). Drafts in these tests are for KRA (Anak Krakatau, Level III).
KRB3_LAT, KRB1_LAT, OUTSIDE_LAT, OTHER_LAT, ADVISORY_LAT = -6.10, -6.20, -6.30, -6.40, -6.50
LNG = 105.42


def zones_for(lat: float) -> dict:
    data = copy.deepcopy(MY_LOCATION["data"])
    data["volcano"]["namobj"] = "ANAK KRAKATAU"
    if lat == KRB3_LAT:
        data["volcano"]["indga"] = 3
    elif lat == KRB1_LAT:
        data["volcano"]["indga"] = 1
    elif lat == OTHER_LAT:
        data["volcano"].update(namobj="MERAPI", indga=2)
    elif lat == ADVISORY_LAT:
        data["volcano"] = None
        data["volcano_advisory"] = {"id": 9, "namobj": "Pemodelan Lahar", "indga": 0,
                                    "remark": "Prakiraan; survei deliniasi akurat masih berlangsung"}
    else:
        data["volcano"] = None
    return {"success": True, "data": data}


def my_location(request: httpx.Request) -> httpx.Response:
    return httpx.Response(200, json=zones_for(float(request.url.params["lat"])))


@pytest.fixture
def api(mocked_magma, cfg):  # noqa: F811
    mocked_magma.get(MY_LOCATION_URL).mock(side_effect=my_location)
    mocked_magma.get(f"{V2}/area/provinces").mock(return_value=httpx.Response(200, json=PROVINCES))
    mocked_magma.get(f"{V2}/area/provinces/11/cities").mock(return_value=httpx.Response(200, json=CITIES))
    mocked_magma.get(f"{V2}/area/cities/1107/districts").mock(
        return_value=httpx.Response(200, json=load_fixture("area_cities_id_districts__200.json")))
    with TestClient(create_app(cfg), base_url=TEST_BASE_URL) as c:
        login(c, "operator")
        c.mocked = mocked_magma
        yield c


def add_village(c, name: str, lat: float, **extra) -> dict:
    r = c.post("/api/villages", json={"name": name, "lat": lat, "lng": LNG, **extra})
    assert r.status_code == 201, r.text
    return r.json()


def simulate_kra(c) -> dict:
    r = c.post("/api/simulation", json={"kind": "level_change", "code": "KRA"})
    assert r.status_code == 201, r.text
    return c.get(f"/api/drafts/{r.json()['draft_id']}").json()


def village_lines(body: str) -> str:
    """The village part of a message body."""
    start = body.find("Desa/kelurahan (")
    end = body.find("Sumber: ", start)
    return body[start:end] if start >= 0 else ""


# --- my-location parsing ---------------------------------------------------------


def test_parse_zones_from_fixture():
    z = parse_zones(MY_LOCATION["data"])
    assert z["kab_kota"] == "MAGELANG"
    assert z["krb"] == {"volcano_name": "MERAPI", "level": 3,
                        "remark": MY_LOCATION["data"]["volcano"]["remark"]}
    assert z["ground_movement"]["level"] == "Tinggi"
    assert z["earthquake"]["kelas"] == "Kawasan Rawan Bencana Gempabumi Rendah"
    assert z["tsunami"] is None and z["volcano_advisory"] is None
    assert "fcode" not in str(z)  # map-layer IDs are dropped


def test_advisory_is_never_a_krb_level():
    z = parse_zones(zones_for(ADVISORY_LAT)["data"])
    assert z["krb"] is None
    assert z["volcano_advisory"] == {"name": "Pemodelan Lahar",
                                     "remark": "Prakiraan; survei deliniasi akurat masih berlangsung"}
    assert "level" not in z["volcano_advisory"]

    # A KRB level 0 in `volcano` is not a KRB zone either.
    data = copy.deepcopy(MY_LOCATION["data"])
    data["volcano"]["indga"] = 0
    assert parse_zones(data)["krb"] is None

    section = village_section({"id": 1, "name": "Desa A", "kecamatan": "", "contact_label": "", "zones": z},
                              "Anak Krakatau", 3)
    assert section["krb"] is None and section["krb_label"] is None and section["response"] is None
    body = DraftBuilder.render_body(
        {**_minimal_locked(), "villages": [section]},
        {"pusdalops_contact": "", "notes": "", "village_notes": {}, "selected_village_ids": [1]},
    )
    part = village_lines(body)
    assert "Pemodelan, bukan KRB (Pemodelan Lahar): Prakiraan; survei deliniasi akurat masih berlangsung" in part
    assert "Di luar KRB G. Anak Krakatau" in part
    for label in ("KRB I ", "KRB II ", "KRB III "):
        assert label not in part


def test_same_volcano_matching():
    assert same_volcano("MERAPI", "Merapi")
    assert same_volcano("ANAK KRAKATAU", "Anak Krakatau")
    assert same_volcano("G. Semeru", "Semeru")
    assert not same_volcano("MERAPI", "Merbabu")
    assert not same_volcano(None, "Merapi")


def _minimal_locked() -> dict:
    return {
        "hazard": "volcano", "subtype": "level_change", "title": "G. Anak Krakatau: Level III (Siaga)",
        "subject_name": "Anak Krakatau", "simulated": False, "event_time_label": "x", "level_label": "x",
        "recommendation": "x", "recommendation_source": {"noticenumber": None, "date": None}, "notes": [], "attached_eruptions": [],
        "source": "s", "source_url": None, "issued_label": "i", "updated_label": None,
        "next_update_label": None, "disclaimer": "d", "glossary": [],
    }


def test_draft_from_before_phase_6_still_renders():
    body = DraftBuilder.render_body(_minimal_locked(), {"pusdalops_contact": "", "notes": ""})
    assert "Desa/kelurahan" not in body


# --- villages API ------------------------------------------------------------------


@pytest.mark.parametrize("lat,lng", [(20.0, LNG), (-12.0, LNG), (-6.1, 90.0), (-6.1, 150.0)])
def test_coordinates_outside_indonesia_rejected(api, lat, lng):
    r = api.post("/api/villages", json={"name": "X", "lat": lat, "lng": lng})
    assert r.status_code == 422


def test_village_saved_with_zones(api):
    v = add_village(api, "Desa Puncak", KRB3_LAT, kecamatan="Rajabasa", contact_label="Kasi Trantib")
    assert v["zones"]["krb"]["level"] == 3 and v["zones_fetched_at"] and v["zones_error"] is None
    assert v["warnings"] == []  # no area configured yet: nothing to compare with
    assert [x["name"] for x in api.get("/api/villages").json()] == ["Desa Puncak"]


def test_regency_mismatch_is_a_warning_not_an_error(api):
    r = api.put("/api/config/area", json={"province_id": "11", "city_id": "1107", "volcano_codes": ["KRA"]})
    assert r.status_code == 200, r.text
    v = add_village(api, "Desa A", KRB3_LAT)  # my-location says MAGELANG
    assert v["zones"] is not None
    assert v["warnings"] == ["Koordinat berada di MAGELANG, bukan KABUPATEN ACEH BARAT."]


@pytest.mark.parametrize("kab_kota,city_name,warn", [
    ("MAGELANG", "KABUPATEN MAGELANG", False),
    ("KOTA MAGELANG", "KOTA MAGELANG", False),
    ("KOTA MAGELANG", "KABUPATEN MAGELANG", True),  # a city never matches the regency of that name
    ("MAGELANG", "KOTA MAGELANG", True),
])
def test_regency_comparison(kab_kota, city_name, warn):
    from app.localise.service import _region

    assert (_region(kab_kota) != _region(city_name)) is warn


def test_magma_failure_keeps_village_and_refresh_fills_zones(api):
    route = api.mocked.get(MY_LOCATION_URL)
    route.mock(return_value=httpx.Response(400, json={"success": False}))  # no retry, no wait
    r = api.post("/api/villages", json={"name": "Desa B", "lat": KRB1_LAT, "lng": LNG})
    assert r.status_code == 201, r.text
    v = r.json()
    assert v["zones"] is None and v["zones_error"] and v["warnings"]

    route.mock(side_effect=my_location)
    r = api.post(f"/api/villages/{v['id']}/refresh-zones")
    assert r.status_code == 200, r.text
    v = r.json()
    assert v["zones"]["krb"]["level"] == 1 and v["zones_error"] is None


def test_moving_a_village_fetches_its_zones_again(api):
    v = add_village(api, "Desa C", KRB3_LAT)
    r = api.put(f"/api/villages/{v['id']}", json={"lat": OUTSIDE_LAT})
    assert r.status_code == 200, r.text
    assert r.json()["zones"]["krb"] is None
    r = api.put(f"/api/villages/{v['id']}", json={"contact_label": "Sekdes"})
    assert r.json()["contact_label"] == "Sekdes" and r.json()["lat"] == OUTSIDE_LAT


def test_delete_deactivates(api):
    v = add_village(api, "Desa D", KRB3_LAT)
    assert api.delete(f"/api/villages/{v['id']}").json()["active"] is False
    assert api.get("/api/villages").json() == []
    assert len(api.get("/api/villages?include_inactive=true").json()) == 1
    assert api.put("/api/villages/999", json={"name": "X"}).status_code == 404


def test_coordinator_cannot_change_villages_or_area(api):
    v = add_village(api, "Desa E", KRB3_LAT)
    login(api, "koordinator")
    assert api.get("/api/villages").status_code == 200
    assert api.get("/api/config/area").status_code == 200
    assert api.post("/api/villages", json={"name": "X", "lat": KRB3_LAT, "lng": LNG}).status_code == 403
    assert api.put(f"/api/villages/{v['id']}", json={"name": "X"}).status_code == 403
    assert api.delete(f"/api/villages/{v['id']}").status_code == 403
    assert api.post(f"/api/villages/{v['id']}/refresh-zones").status_code == 403
    r = api.put("/api/config/area", json={"province_id": "11", "city_id": "1107", "volcano_codes": ["KRA"]})
    assert r.status_code == 403


# --- area setup -------------------------------------------------------------------------


def test_area_falls_back_to_env_until_saved(api):
    a = api.get("/api/config/area").json()
    assert a["configured"] is False and a["volcano_codes"] == ["KRA"]  # cfg's WATCH_VOLCANO_CODES

    r = api.put("/api/config/area", json={"province_id": "11", "city_id": "1107",
                                          "volcano_codes": ["kra", "SMR", "KRA"],
                                          "pusdalops_contact": "Pusdalops BPBD, 0812-0000-0000"})
    assert r.status_code == 200, r.text
    a = r.json()
    assert a["configured"] is True
    assert (a["province_name"], a["city_name"]) == ("ACEH", "KABUPATEN ACEH BARAT")
    assert a["volcano_codes"] == ["KRA", "SMR"]
    assert api.get("/api/health").json()["watcher"]["watched_codes"] == ["KRA", "SMR"]


@pytest.mark.parametrize("body,detail", [
    ({"province_id": "99", "city_id": "1107", "volcano_codes": ["KRA"]}, "province"),
    ({"province_id": "11", "city_id": "3308", "volcano_codes": ["KRA"]}, "city_id"),
    ({"province_id": "11", "city_id": "1107", "volcano_codes": ["XYZ"]}, "XYZ"),
])
def test_area_rejects_unknown_ids(api, body, detail):
    r = api.put("/api/config/area", json=body)
    assert r.status_code == 422 and detail in r.json()["detail"]


def test_reference_lists(api):
    assert {"id": "11", "name": "ACEH"} in api.get("/api/ref/provinces").json()
    assert api.get("/api/ref/provinces/11/cities").json()[0] == {"id": "1107", "name": "KABUPATEN ACEH BARAT"}
    kra = next(v for v in api.get("/api/ref/volcanoes").json() if v["code"] == "KRA")
    assert kra["name"] == "Anak Krakatau"
    assert kra["province_ids"] == ["18"] and kra["province"] == "Lampung"
    assert {"id": "1107062", "name": "ARONGAN LAMBALEK"} in api.get("/api/ref/cities/1107/districts").json()
    assert api.get("/api/ref/cities/abc/districts").status_code == 422


@pytest.mark.parametrize("text,names", [
    ("Daerah Istimewa Yogyakarta dan Jawa Tengah", ["DI YOGYAKARTA", "JAWA TENGAH"]),  # Merapi
    ("Daerah Istimewa Aceh", ["ACEH"]),
    ("Jambi, Sumatera Barat", ["JAMBI", "SUMATERA BARAT"]),
    ("Maluku Utara", ["MALUKU UTARA"]),  # not MALUKU
    ("  jawa   timur ", ["JAWA TIMUR"]),
    ("", []),
    (None, []),
    ("Atlantis", []),
])
def test_province_ids_for(text, names):
    provinces = load_fixture("area_provinces__200.json")["data"]
    by_name = {p["name"]: p["id"] for p in provinces}
    assert province_ids_for(text, provinces) == [by_name[n] for n in names]


def test_every_volcano_province_text_matches_a_province():
    provinces = load_fixture("area_provinces__200.json")["data"]
    unmatched = [(v["ga_code"], v["ga_prov_gapi"]) for v in load_fixture("volcano_list__200.json")
                 if v.get("ga_prov_gapi") and not province_ids_for(v["ga_prov_gapi"], provinces)]
    assert unmatched == []


def save_codes(engine, codes: list[str]) -> None:
    with Session(engine) as db:
        db.add(AreaConfig(id=1, volcano_codes=codes, updated_at=utcnow()))
        db.commit()


def test_watcher_codes_follow_the_area(cfg, engine):
    w = Watcher(cfg, magma=None, engine=engine)
    assert w.codes == ["KRA"]  # WATCH_VOLCANO_CODES until the area is saved
    save_codes(engine, ["SMR"])
    assert w.codes == ["SMR"] and watched_codes(engine, cfg) == ["SMR"]


async def test_watcher_with_no_codes_makes_no_magma_call(cfg, engine):
    save_codes(engine, [])

    class NoCalls:
        budget = type("B", (), {"soft_cap_reached": False})()

        async def get(self, *a, **kw):
            raise AssertionError("no MAGMA call expected")

    w = Watcher(cfg, magma=NoCalls(), engine=engine)
    assert await w.poll_volcano_levels() == 0
    assert await w.poll_eruptions() == 0
    assert "no volcano codes" in w.job_states()["poll_volcano_levels"]["note"]


# --- per-village sections in drafts (exit check) ------------------------------------------


def test_draft_has_one_section_per_village(api):
    api.put("/api/config/area", json={"province_id": "11", "city_id": "1107", "volcano_codes": ["KRA"],
                                      "pusdalops_contact": "Pusdalops BPBD, 0812-0000-0000"})
    a = add_village(api, "Desa Atas", KRB3_LAT, kecamatan="Rajabasa", contact_label="Kasi Trantib")
    b = add_village(api, "Desa Bawah", KRB1_LAT)
    c = add_village(api, "Desa Kota", OUTSIDE_LAT)
    d = simulate_kra(api)

    assert d["editable"]["selected_village_ids"] == sorted([a["id"], b["id"], c["id"]])
    assert d["editable"]["pusdalops_contact"] == "Pusdalops BPBD, 0812-0000-0000"
    sections = {v["name"]: v for v in d["locked"]["villages"]}
    assert sections["Desa Atas"]["krb_label"] == "KRB III"
    assert sections["Desa Bawah"]["krb_label"] == "KRB I"
    assert sections["Desa Kota"]["krb"] is None

    part = village_lines(d["body"])
    assert part.startswith("Desa/kelurahan (3):")
    assert "- Desa Atas, Kec. Rajabasa (kontak: Kasi Trantib)" in part
    assert "KRB III G. Anak Krakatau: sering terlanda aliran awan panas" in part
    # Level III: each zone gets its own sentence of Andreastuti Table 1.
    assert ("Respons yang diharapkan: Masyarakat di KRB III tidak diizinkan beraktivitas sehari-hari "
            "dan perlu bersiap mengungsi.") in part
    assert ("Respons yang diharapkan: Masyarakat di KRB I perlu meningkatkan kewaspadaan dan tidak boleh "
            "beraktivitas di sepanjang lembah sungai yang berhulu di atau dekat puncak gunung api.") in part
    assert "- Desa Kota\n  Di luar KRB G. Anak Krakatau" in part
    assert "Gerakan tanah: Tinggi | Gempa bumi: Kawasan Rawan Bencana Gempabumi Rendah | Tsunami: -" in part
    # The translation is labelled; the message doesn't claim to carry the English original.
    assert "(Respons yang diharapkan: terjemahan tim dari Andreastuti et al. (2023), Tabel 1" in part
    assert "teks asli" not in part
    assert sections["Desa Atas"]["response"]["original"] == (
        "Community in HZ III are not permitted to carry out daily activities and should prepare to evacuate")
    assert {g["term"] for g in d["locked"]["glossary"]} >= {"KRB III", "KRB I"}


def test_village_in_another_volcanos_krb(api):
    add_village(api, "Desa Lain", OTHER_LAT)
    d = simulate_kra(api)
    part = village_lines(d["body"])
    assert "Di luar KRB G. Anak Krakatau (berada di KRB II G. Merapi)" in part
    assert "Respons yang diharapkan" not in part


def test_deselect_and_village_notes(api):
    a = add_village(api, "Desa Atas", KRB3_LAT)
    b = add_village(api, "Desa Bawah", KRB1_LAT)
    d = simulate_kra(api)
    r = api.patch(f"/api/drafts/{d['id']}", json={"version": d["version"], "editable": {
        "selected_village_ids": [a["id"]], "village_notes": {str(a["id"]): "Titik kumpul: balai desa."}}})
    assert r.status_code == 200, r.text
    part = village_lines(r.json()["body"])
    assert part.startswith("Desa/kelurahan (1):") and "Desa Bawah" not in part
    assert "Catatan BPBD: Titik kumpul: balai desa." in part

    d = r.json()
    r = api.patch(f"/api/drafts/{d['id']}", json={"version": d["version"],
                                                    "editable": {"selected_village_ids": [b["id"], 999]}})
    assert r.status_code == 422 and "999" in r.json()["detail"]
    r = api.patch(f"/api/drafts/{d['id']}", json={"version": d["version"],
                                                    "editable": {"village_notes": {"999": "x"}}})
    assert r.status_code == 422


def test_approved_message_keeps_its_village_sections(api):
    v = add_village(api, "Desa Atas", KRB3_LAT)
    d = simulate_kra(api)
    api.post(f"/api/drafts/{d['id']}/submit")
    login(api, "koordinator")
    approved = api.post(f"/api/drafts/{d['id']}/approve", json={"version": d["version"]}).json()
    login(api, "operator")
    api.put(f"/api/villages/{v['id']}", json={"name": "Desa Diganti", "lat": OUTSIDE_LAT})
    add_village(api, "Desa Baru", KRB1_LAT)
    after = api.get(f"/api/drafts/{d['id']}").json()
    assert after["body"] == approved["body"] and "Desa Atas" in after["body"]


def test_rebuild_keeps_selection_and_adds_new_villages(api):
    a = add_village(api, "Desa Atas", KRB3_LAT)
    b = add_village(api, "Desa Bawah", KRB1_LAT)
    d = simulate_kra(api)
    d = api.patch(f"/api/drafts/{d['id']}", json={"version": d["version"],
                                                    "editable": {"selected_village_ids": [a["id"]]}}).json()
    c = add_village(api, "Desa Baru", OUTSIDE_LAT)
    r = api.post(f"/api/drafts/{d['id']}/rebuild")
    assert r.status_code == 200, r.text
    rebuilt = r.json()
    assert {v["name"] for v in rebuilt["locked"]["villages"]} == {"Desa Atas", "Desa Bawah", "Desa Baru"}
    assert rebuilt["editable"]["selected_village_ids"] == [a["id"], c["id"]]
    assert b["id"] not in rebuilt["editable"]["selected_village_ids"]
