"""Desa list from emsifa v2 (app/localise/wilayah.py): matched by name, cached, never fatal."""

import httpx
import pytest
import respx

from app.localise.wilayah import BASE_URL, WilayahClient, WilayahUnavailable, norm
from tests.conftest import login

REGENCIES_33 = {"data": [
    {"id": "33.08", "name": "Kabupaten Magelang"},
    {"id": "33.71", "name": "Kota Magelang"},
]}
DISTRICTS_3308 = {"data": [{"id": "33.08.05", "name": "Srumbung"}, {"id": "33.08.06", "name": "Dukun"}]}
VILLAGES_330805 = {"data": [
    {"id": "33.08.05.2002", "name": "Pandanretno", "lat": -7.570759861310754, "lng": 110.33807256834329},
    {"id": "33.08.05.2001", "name": "Sudimoro", "lat": -7.622422303337739, "lng": 110.3418960998812},
    {"id": "33.08.05.2003", "name": "Tanpa Titik"},
]}
# Kemendagri codes differ from MAGMA's: MAGMA's 1107 Aceh Barat is 11.05 here.
REGENCIES_11 = {"data": [{"id": "11.05", "name": "Kabupaten Aceh Barat"}, {"id": "11.07", "name": "Kabupaten Pidie"}]}


class Clock:
    t = 0.0

    def __call__(self):
        return self.t


@pytest.fixture
def emsifa():
    with respx.mock(base_url=BASE_URL, assert_all_called=False) as r:
        r.get("/regencies/33.json").mock(return_value=httpx.Response(200, json=REGENCIES_33))
        r.get("/districts/33.08.json").mock(return_value=httpx.Response(200, json=DISTRICTS_3308))
        r.get("/villages/33.08.05.json").mock(return_value=httpx.Response(200, json=VILLAGES_330805))
        r.get("/regencies/11.json").mock(return_value=httpx.Response(200, json=REGENCIES_11))
        yield r


@pytest.mark.parametrize("a,b,same", [
    ("KABUPATEN MAGELANG", "Kabupaten Magelang", True),
    ("Kab. Magelang", "KABUPATEN MAGELANG", True),
    ("KOTA MAGELANG", "Kabupaten Magelang", False),
    ("Tiro/Truseb", "TIRO / TRUSEB", True),
])
def test_norm(a, b, same):
    assert (norm(a) == norm(b)) is same


async def test_villages_matched_by_name_sorted_with_points(emsifa):
    w = WilayahClient()
    out = await w.villages("33", "KABUPATEN MAGELANG", "SRUMBUNG")
    assert out == [
        {"name": "Pandanretno", "lat": -7.57076, "lng": 110.338073},
        {"name": "Sudimoro", "lat": -7.622422, "lng": 110.341896},
        {"name": "Tanpa Titik", "lat": None, "lng": None},
    ]
    await w.aclose()


async def test_kota_is_not_kabupaten(emsifa):
    kota = emsifa.get("/districts/33.71.json").mock(return_value=httpx.Response(200, json={"data": []}))
    w = WilayahClient()
    assert await w.villages("33", "KOTA MAGELANG", "SRUMBUNG") == []
    assert kota.called
    await w.aclose()


async def test_regency_found_by_name_not_by_magma_code(emsifa):
    emsifa.get("/districts/11.05.json").mock(return_value=httpx.Response(200, json={"data": []}))
    pidie = emsifa.get("/districts/11.07.json")
    w = WilayahClient()
    assert await w.villages("11", "KABUPATEN ACEH BARAT", "JOHAN PAHLAWAN") == []
    assert emsifa.calls.last.request.url.path.endswith("/districts/11.05.json") and not pidie.called
    await w.aclose()


async def test_unknown_names_give_empty_list(emsifa):
    w = WilayahClient()
    assert await w.villages("33", "KABUPATEN ATLANTIS", "SRUMBUNG") == []
    assert await w.villages("33", "KABUPATEN MAGELANG", "ATLANTIS") == []
    await w.aclose()


async def test_missing_province_file_is_empty(emsifa):
    emsifa.get("/regencies/99.json").mock(return_value=httpx.Response(404))
    w = WilayahClient()
    assert await w.villages("99", "KABUPATEN X", "Y") == []
    await w.aclose()


async def test_cached_for_a_day(emsifa):
    clock = Clock()
    w = WilayahClient(now=clock)
    await w.villages("33", "KABUPATEN MAGELANG", "SRUMBUNG")
    assert emsifa.calls.call_count == 3
    clock.t = 23 * 3600
    await w.villages("33", "KABUPATEN MAGELANG", "SRUMBUNG")
    assert emsifa.calls.call_count == 3
    clock.t = 25 * 3600
    await w.villages("33", "KABUPATEN MAGELANG", "SRUMBUNG")
    assert emsifa.calls.call_count == 6
    await w.aclose()


@pytest.mark.parametrize("response", [
    httpx.Response(500),
    httpx.Response(200, text="<html>"),
    httpx.Response(200, json={"oops": 1}),
])
async def test_bad_answers_raise_unavailable(emsifa, response):
    emsifa.get("/regencies/33.json").mock(return_value=response)
    w = WilayahClient()
    with pytest.raises(WilayahUnavailable):
        await w.villages("33", "KABUPATEN MAGELANG", "SRUMBUNG")
    await w.aclose()


async def test_network_error_raises_unavailable(emsifa):
    emsifa.get("/regencies/33.json").mock(side_effect=httpx.ConnectTimeout("slow"))
    w = WilayahClient()
    with pytest.raises(WilayahUnavailable):
        await w.villages("33", "KABUPATEN MAGELANG", "SRUMBUNG")
    await w.aclose()


async def test_odd_ids_never_reach_a_path(emsifa):
    emsifa.get("/regencies/33.json").mock(return_value=httpx.Response(200, json={"data": [
        {"id": "../../etc", "name": "Kabupaten Magelang"}]}))
    w = WilayahClient()
    assert await w.villages("33", "KABUPATEN MAGELANG", "SRUMBUNG") == []
    assert emsifa.calls.call_count == 1
    await w.aclose()


def test_desa_route(client, emsifa):
    login(client)
    r = client.get("/api/ref/desa", params={"province_id": "33", "city_name": "KABUPATEN MAGELANG",
                                            "kecamatan": "Srumbung"})
    assert r.status_code == 200
    body = r.json()
    assert [v["name"] for v in body["villages"]] == ["Pandanretno", "Sudimoro", "Tanpa Titik"]
    assert "emsifa" in body["source"]
    assert client.get("/api/ref/desa", params={"province_id": "x", "city_name": "a", "kecamatan": "b"}).status_code == 422


def test_desa_route_when_emsifa_is_down(client, emsifa):
    emsifa.get("/regencies/33.json").mock(return_value=httpx.Response(502))
    login(client)
    r = client.get("/api/ref/desa", params={"province_id": "33", "city_name": "KABUPATEN MAGELANG",
                                            "kecamatan": "Srumbung"})
    assert r.status_code == 503 and "manual" in r.json()["detail"]


def test_desa_route_needs_login(client):
    assert client.get("/api/ref/desa", params={"province_id": "33", "city_name": "a", "kecamatan": "b"}).status_code == 401

