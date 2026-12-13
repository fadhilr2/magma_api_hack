"""Desa list with coordinates, on demand from emsifa/api-wilayah-indonesia v2 (MIT, per its README).

MAGMA's area data stops at kecamatan, so the Desa form's village list and the
village's centre point come from this public static API instead. Its codes are
Kemendagri's (``33.08.05``), not MAGMA's (``3308050``), and they differ in places
(MAGMA 1107 is Aceh Barat, Kemendagri 11.07 is Pidie), so regency and kecamatan
are matched by name inside the province. No match means an empty list: the form
then works as before (name and coordinates typed by hand).

Successful lookups are kept in memory for 24 h (one worker, so one cache).
"""

import re
import time
from collections.abc import Callable

import httpx

BASE_URL = "https://www.emsifa.com/api-wilayah-indonesia/v2"
SOURCE = "Data wilayah: emsifa/api-wilayah-indonesia (MIT)"
TTL_S = 24 * 60 * 60
TIMEOUT_S = 8.0
_ID = re.compile(r"\d{2}(\.\d{2,4}){0,3}")  # 33, 33.08, 33.08.05: the only ids put into a path


class WilayahUnavailable(Exception):
    """emsifa did not answer, or answered with something unexpected."""


def norm(name: str) -> str:
    """'KABUPATEN MAGELANG', 'Kabupaten Magelang', 'Kab. Magelang' -> 'KABUPATENMAGELANG'.

    'Kota Magelang' stays different from 'Kabupaten Magelang'.
    """
    upper = name.upper()
    upper = re.sub(r"^KAB\.?\s+", "KABUPATEN ", upper)
    return re.sub(r"[^A-Z0-9]", "", upper)


class WilayahClient:
    def __init__(self, http: httpx.AsyncClient | None = None, now: Callable[[], float] = time.monotonic):
        self._http = http or httpx.AsyncClient(base_url=BASE_URL, timeout=TIMEOUT_S, follow_redirects=True)
        self._now = now
        self._cache: dict[str, tuple[float, list[dict]]] = {}

    async def aclose(self) -> None:
        await self._http.aclose()

    async def _list(self, path: str) -> list[dict]:
        """``data`` of one static file; a missing file (404) is an empty list."""
        hit = self._cache.get(path)
        if hit and self._now() - hit[0] < TTL_S:
            return hit[1]
        try:
            resp = await self._http.get(path)
        except httpx.HTTPError as e:
            raise WilayahUnavailable(str(e)) from e
        if resp.status_code == 404:
            data: list[dict] = []
        elif resp.status_code != 200:
            raise WilayahUnavailable(f"HTTP {resp.status_code}")
        else:
            try:
                data = resp.json().get("data")
            except (ValueError, AttributeError) as e:
                raise WilayahUnavailable("not JSON") from e
            if not isinstance(data, list):
                raise WilayahUnavailable("no data list")
        self._cache[path] = (self._now(), data)
        return data

    async def villages(self, province_id: str, city_name: str, kecamatan: str) -> list[dict]:
        """Desa of a kecamatan as [{name, lat, lng}], sorted by name; [] when not found."""
        regency = _find(await self._list(f"regencies/{province_id}.json"), city_name)
        if regency is None:
            return []
        district = _find(await self._list(f"districts/{regency['id']}.json"), kecamatan)
        if district is None:
            return []
        out = []
        for v in await self._list(f"villages/{district['id']}.json"):
            name = v.get("name")
            if not isinstance(name, str) or not name.strip():
                continue
            lat, lng = v.get("lat"), v.get("lng")
            has_point = isinstance(lat, int | float) and isinstance(lng, int | float)
            out.append({"name": name.strip(),
                        "lat": round(lat, 6) if has_point else None,
                        "lng": round(lng, 6) if has_point else None})
        return sorted(out, key=lambda v: v["name"])


def _find(items: list[dict], name: str) -> dict | None:
    want = norm(name)
    return next((i for i in items if isinstance(i.get("name"), str) and norm(i["name"]) == want
                 and isinstance(i.get("id"), str) and _ID.fullmatch(i["id"])), None)
