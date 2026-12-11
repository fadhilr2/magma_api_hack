# MAGMA - OPEN API v2 (Public)

> Generated from the Postman docs at https://documenter.getpostman.com/view/8106830/2sBY4Mu1rW by `tools/postman_to_md.py`. Do not edit by hand: re-run the script. Example bodies are trimmed; full examples are in `magma-api.postman_collection.json`.

Private and Public Geohazard API (Application Programming Interface) for Indonesia — earthquakes, tsunamis, volcanic activity, and ground movements — published by Pusat Vulkanologi dan Mitigasi Bencana Geologi Indonesia - PVMBG (Center for Volcanology and Geological Hazard Mitigation, CVGHM), served in near real time, managed by Tim Kerja Instrumentasi, Data dan Informasi.

This collection covers:

1. Volcano status: activity level, periodic activity reports (VAR), eruption events (VEN), aviation ash-cloud notices (VONA), CCTV/thermal camera imagery, and helicorder seismograms
2. Ground-movement (landslide) events and PVMBG's field response
3. Earthquake and tsunami-potential Geological Analysis
4. Cross-domain status summaries and dashboard aggregates (**Status dan Informasi**, **Geohazard Dashboard**)
5. A GeoServer WMS passthrough for rendering hazard map layers, plus a point-in-polygon geohazard lookup (**Geospatial API**)
6. CAP (Common Alerting Protocol) XML alerts for aviation and emergency-broadcast systems

Start at **Authentication > Login** to get a Bearer token — required for every hazard-domain endpoint under **Geohazard API**. **Geospatial API** and **Common Alerting Protocol (CAP)** need no token.

## Contents

- [Authentication](#authentication)
  - [Login](#login)
- [Geohazard API](#geohazard-api)
  - [Status dan Informasi](#status-dan-informasi)
    - [Daftar Laporan Khusus](#daftar-laporan-khusus)
    - [Detail Laporan Khusus](#detail-laporan-khusus)
    - [Daftar Gunung Api Aktif](#daftar-gunung-api-aktif)
    - [Tingkat Aktivitas Gunung Api](#tingkat-aktivitas-gunung-api)
    - [Tingkat Aktivitas Gunung Api dan Tanggal Berlaku](#tingkat-aktivitas-gunung-api-dan-tanggal-berlaku)
    - [Highlights](#highlights)
  - [Gunung Api](#gunung-api)
    - [VAR (Volcano Activity Report)](#var-volcano-activity-report)
      - [Daftar Laporan](#daftar-laporan)
      - [Laporan Aktivitas per Gunung Api](#laporan-aktivitas-per-gunung-api)
      - [Laporan Aktivitas by Code dan Noticenumber](#laporan-aktivitas-by-code-dan-noticenumber)
      - [Cari Laporan](#cari-laporan)
    - [VEN (Volcano Eruption Notice)](#ven-volcano-eruption-notice)
      - [Daftar Kejadian Letusan](#daftar-kejadian-letusan)
      - [Data per Kejadian Letusan](#data-per-kejadian-letusan)
      - [Kejadian Letusan Terkini](#kejadian-letusan-terkini)
      - [Cari Kejadian Letusan](#cari-kejadian-letusan)
    - [VONA (Volcano Observatory Notice for Aviation)](#vona-volcano-observatory-notice-for-aviation)
      - [Daftar VONA](#daftar-vona)
      - [VONA by ID](#vona-by-id)
      - [VONA Terkini](#vona-terkini)
      - [Cari VONA](#cari-vona)
    - [Visual](#visual)
      - [Visual Monitoring](#visual-monitoring)
      - [Visual by ID](#visual-by-id)
    - [Seismik](#seismik)
      - [Helicorder](#helicorder)
      - [Render](#render)
  - [Gerakan Tanah](#gerakan-tanah)
    - [Daftar Tanggapan Gerakan Tanah](#daftar-tanggapan-gerakan-tanah)
    - [Gerakan Tanah by ID](#gerakan-tanah-by-id)
    - [Tanggapan Kejadian Terkini](#tanggapan-kejadian-terkini)
    - [Cari Tanggapan Kejadian](#cari-tanggapan-kejadian)
  - [Gempa Bumi](#gempa-bumi)
    - [Daftar Kajian Gempa Bumi](#daftar-kajian-gempa-bumi)
    - [Gempa by ID](#gempa-by-id)
    - [Kejadian Gempa Bumi Terkini](#kejadian-gempa-bumi-terkini)
    - [Cari Kejadian Gempa Bumi](#cari-kejadian-gempa-bumi)
  - [Geohazard Dashboard](#geohazard-dashboard)
    - [Tingkat Aktivitas Gunung Api](#tingkat-aktivitas-gunung-api)
    - [Rekomendasi Teknis](#rekomendasi-teknis)
    - [Statistics](#statistics)
  - [Wilayah Administratif](#wilayah-administratif)
    - [Daftar Provinsi](#daftar-provinsi)
    - [Daftar Kabupaten dan Kota](#daftar-kabupaten-dan-kota)
    - [Daftar Kecamatan](#daftar-kecamatan)
- [Geospatial API](#geospatial-api)
  - [Geohazard Location Awareness](#geohazard-location-awareness)
  - [WMS Layer](#wms-layer)
  - [Workspaces & Layers](#workspaces-layers)
- [Common Alerting Protocol (CAP)](#common-alerting-protocol-cap)
  - [VONA by Notice Number](#vona-by-notice-number)
  - [VONA by Volcano](#vona-by-volcano)
  - [VEN by UUID](#ven-by-uuid)
  - [Feed](#feed)

## Authentication

Contains: **Login**

Every `/api/v2/**` endpoint requires a Bearer token, obtained here first. Authentication is by `app_id` + `secret_key` — a credential pair issued by PVMBG, not a username/password. The token stays valid for the `app_id`'s whole subscription period (see `days_remaining` on the login response), not a fixed TTL; a disabled or expired `app_id` is rejected with `403`.

To get an `app_id`/`secret_key` pair, submit a formal written request to PVMBG — by letter via email ([pvmbg@esdm.go.id](https://mailto:pvmbg@esdm.go.id)) or through the **PPID ESDM** ([https://ppid.esdm.go.id/](https://ppid.esdm.go.id/)) channel — including:

1. Full name
2. Active email
3. Contactable phone number
4. Institution/organization
5. Purpose of access

### Login

```
POST {{url}}/api/login/stakeholder?app_id={{app-id}}&secret_key={{app-secret}}
```

This endpoint is used to get an access token (Bearer) before calling any /api/v2/** endpoint. Authenticates with an app_id and secret_key issued by PVMBG, not a username/password.

##### Parameters

| Key | Overview | Value |
|---|---|---|
| app_id | Application ID (UUID) issued by PVMBG | `string(uuid)`, query param |
| secret_key | Secret key paired with that app_id | `string`, query param |

The token is valid for the app_id's subscription period (see `days_remaining`), not a fixed interval. A disabled or expired app_id is rejected (403).
It expires at the end of the `expired_at` day: 00:00 UTC (07:00 WIB) the next day. Revoking or disabling the app_id ends it at once (401).

**Log in once, store the token and reuse it on every request until it expires.** Don't log in before each call: logins are limited per app_id (see Limits below).

##### Response

| Key | Overview | Value |
|---|---|---|
| token | Bearer token, sent as `Authorization: Bearer {token}` on every /api/v2/** request | `string` |
| type | Always "Bearer" | `string` |
| days_remaining | Days left on the app_id's validity, computed from expired_at | `int` |
| expired_at | app_id expiry date | `string` |

##### Errors

| Code | Cause |
|---|---|
| 401 | app_id is not a valid UUID, or app_id / secret_key don't match (same message for both: `Invalid app_id or secret_key`) |
| 403 | app_id disabled or past expired_at |
| 429 | Login limit reached for this app_id (see Limits). The `Retry-After` header gives the seconds to wait |

##### Limits

Counted per app_id, over one hour from the first attempt.

| Limit | Value | Over the limit (429) |
|---|---|---|
| Successful logins | 1 per hour | `Login limit reached; reuse your existing token` |
| Failed attempts | 10 per hour | `Too many failed login attempts; try again later`, even with the correct secret_key, until `Retry-After` has passed |

**Example: Response - Login** (200 OK)

```json
{
  "token": "issued_token",
  "type": "Bearer",
  "days_remaining": 624,
  "expired_at": "2028-04-09 00:00:00"
}
```

**Example: Response - Invalid credentials (401)** (401 Unauthorized)

```json
{
  "message": "Invalid app_id or secret_key"
}
```

**Example: Response - Login limit reached (429)** (429 Too Many Requests)

```json
{
  "message": "Login limit reached; reuse your existing token"
}
```

## Geohazard API

Public geohazard data for Indonesia, served in near real time. Most hazard-domain endpoints below follow one of four shapes:

- **Index** — list of available records
- **Show** — a single record by id
- **Latest** — the most recent record
- **Search/filter** — records matching query parameters (date range, `start_date`/`end_date` as `YYYY-MM-DD`, both bounded in UTC — not the volcano's local WIB/WITA)

**Geohazard Dashboard**'s endpoints are aggregation, not this shape; **Seismik**'s are image lookups, not this shape.

Sub-folders group endpoints by hazard domain: **Status dan Informasi** (cross-domain summaries), **Gunung Api** (volcano: VAR/VEN/VONA/Visual/Seismik), **Gerakan Tanah** (ground movement/landslide), **Gempa Bumi** (earthquake/tsunami), and **Geohazard Dashboard** (aggregated summaries for dashboard use).

Auth is set once, at the collection level, and applies to every hazard-domain endpoint above (Bearer token from **Authentication > Login**). **Geospatial API** and **Common Alerting Protocol (CAP)** need no token — the server ignores it there even though Postman still attaches one by inheritance.

### Rate limits

Every `/api/v2` request is counted per credential (app_id), not per IP:

| Window | Limit |
|---|---|
| Per minute | 60 requests |
| Per day (resets 00:00 UTC = 07:00 WIB) | 5,000 requests |

Over either limit the API answers `429` with a `Retry-After` header (seconds until the window resets) and `X-RateLimit-Limit`. The request is not served and not counted. Wait `Retry-After` seconds before retrying; don't retry in a loop.

```
{ "message": "Rate limit exceeded: 60 requests per minute" }

```

### Status dan Informasi

Contains: **Daftar Laporan Khusus**, **Detail Laporan Khusus**, **Daftar Gunung Api Aktif**, **Tingkat Aktivitas Gunung Api**, **Tingkat Aktivitas Gunung Api dan Tanggal Berlaku**, **Highlights**

General-purpose status and reference endpoints that aren't specific to a single hazard type: PVMBG press releases (list + detail), the reference list of active volcanoes (code/name/coordinates), current volcano activity levels, and a **Highlights** feed that rolls up the single latest item — of any kind — from each hazard domain into one call: whichever came in last, be it a press release, ground-movement response, or earthquake study. (Compare **Geohazard Dashboard**'s `Rekomendasi Teknis`, which returns only the latest *recommendation*, not any latest item.)

#### Daftar Laporan Khusus

```
GET {{url}}/api/v2/press-release?page=1&limit=10&volcode=KRA&end_date=2026-07-25
```

This endpoint is used to get the list of PVMBG press releases (Laporan Khusus). Response contains metadata only (no HTML content) — use Detail Laporan Khusus for the full content.

###### Parameters

| Key | Overview | Value |
|---|---|---|
| search | Free-text search on report title | `string`, optional |
| page | Page number, starting at 1 | `int`, optional, default `1` |
| limit | Items per page. Default 15, max 100 (larger values return 100) | `int`, optional |
| volcode | Filter by volcano code | `string`, optional |
| start_date | Start of publication date range (inclusive) | `date:YYYY-MM-DD`, optional |
| end_date | End of publication date range (inclusive) | `date:YYYY-MM-DD`, optional |

###### Response

Response has 3 main keys: `data` (the reports, fields below), `links` and `meta`.

| Key | Overview | Value |
|---|---|---|
| links | 4 keys: 1. `first` — first page of data. 2. `last` — last page of data. 3. `prev` — previous page (`null` on the first page). 4. `next` — next page (`null` on the last page). | `object` |
| meta | Additional endpoint info: 1. `current_page` — current page 2. `from` — index of the first item on the current page. 3. `last_page` — last page number 4. `path` — API link for the current page. 5. `per_page` — items per page. 6. `to` — index of the last item on the current page 7. `total` — total item count. | `object` |

Fields inside `data`:

| Key | Overview | Value |
|---|---|---|
| id | Report ID | `string(uuid)` |
| title | Report title | `string` |
| route | Slug, used as the path parameter on Detail Laporan Khusus | `string` |
| letter_number | Official letter number of the report | `string` |
| date | Publication date (UTC, ISO 8601) | `string` |
| author | Author name | `string` |
| volcano.code | Related volcano code (if any) | `string\|null` |
| volcano.name | Related volcano name (if any) | `string\|null` |
| thumbnail | Report thumbnail image URL | `string` |
| detail_url | URL to Detail Laporan Khusus | `string` |

**Example: Response - Daftar Laporan Khusus** (200 OK)

```json
{
  "data": [
    {
      "id": "38479f1c-a8ca-4716-9b48-42881c558061",
      "title": "KONFIRMASI VIDEO HOAKS G. ANAK KRAKATAU TANGGAL 4 JULI 2026",
      "route": "konfirmasi-video-hoaks-g-anak-krakatau-tanggal-4-juli-2026",
      "letter_number": "1159.Lap/GL.03/BGL/2026",
      "date": "2026-07-04T18:31:00Z",
      "author": "Muhamad Ryan Nuary Firdaus",
      "volcano": {
        "code": "KRA",
        "name": "Anak Krakatau"
      },
      "thumbnail": "https://vsi.esdm.go.id/data/api/files/74fd5ea9-cbcd-4da7-818a-f5f2718983f0",
      "detail_url": "https://vsi.esdm.go.id/press-release/konfirmasi-video-hoaks-g-anak-krakatau-tanggal-4-juli-2026"
    },
    {
      "id": "ac918abc-1cc9-4f14-bffc-3f3ce57bdf2e",
      "title": "GEJALA PENINGKATAN AKTIVITAS GUNUNGAPI ANAK KRAKATAU TANGGAL 27 JUNI 2026",
      "route": "gejala-peningkatan-aktivitas-gunungapi-anak-krakatau-tanggal-27-juni-2026",
      "letter_number": "1112.Lap/GL.03/BGL/2026",
      "date": "2026-06-27T19:21:00Z",
      "author": "Muhamad Ryan Nuary Firdaus",
      "volcano": {
        "code": "KRA",
        "name": "Anak Krakatau"
      },
      "thumbnail": "https://vsi.esdm.go.id/data/api/files/38d4324b-8a26-44ae-ba42-dc5e16ca256b",
      "detail_url": "https://vsi.esdm.go.id/press-release/gejala-peningkatan-aktivitas-gunungapi-anak-krakatau-tanggal-27-juni-2026"
    },
    "... 2 more item(s) trimmed"
  ],
  "links": {
    "first": "https://vsi.esdm.go.id/data/api/v2/press-release?page=1",
    "last": "https://vsi.esdm.go.id/data/api/v2/press-release?page=1",
    "prev": null,
    "next": null
  },
  "meta": {
    "from": 1,
    "path": "https://vsi.esdm.go.id/data/api/v2/press-release",
    "to": 4,
    "total": 4,
    "current_page": 1,
    "last_page": 1,
    "per_page": 10
  }
}
```

#### Detail Laporan Khusus

```
GET {{url}}/api/v2/press-release/:route
```

This endpoint is used to get the detail of a single press release, including full content. `route` comes from the `route` field on Daftar Laporan Khusus. Every call to this endpoint increments the report's view count (hit).

###### URL variable

| Key | Overview | Value |
|---|---|---|
| route | Report slug (`route` field from Daftar Laporan Khusus) | `string` |

###### Response

Fields inside `data`:

| Key | Overview | Value |
|---|---|---|
| id | Report ID | `string(uuid)` |
| title | Report title | `string` |
| route | Report slug | `string` |
| letter_number | Official letter number | `string` |
| content | Full report content (HTML) | `string` |
| date | Publication date (UTC, ISO 8601) | `string` |
| author | Author name | `string` |
| status | Publication flag: `1` = published, `0` = not published | `int` |
| hit | Report view count (live counter) | `int` |
| volcano.code / volcano.name | Related volcano (if any) | `string\|null` |
| categories | Report categories | `array<string>` |
| tags | Report tags | `array<string>` |
| documents[].name / .url / .caption | Document attachments; `caption` may be `null` | `array` |
| maps[].name / .url / .caption | Map attachments; `caption` may be `null` | `array` |
| images[].name / .url / .caption | Image attachments; `caption` may be `null` | `array` |
| thumbnail | Thumbnail image URL | `string` |
| detail_url | Canonical URL of this report | `string` |

###### Errors

404 if `route` is not found.

**Example: Response - Detail Laporan Khusus** (200 OK)

```json
{
  "success": true,
  "data": {
    "id": "38479f1c-a8ca-4716-9b48-42881c558061",
    "title": "KONFIRMASI VIDEO HOAKS G. ANAK KRAKATAU TANGGAL 4 JULI 2026",
    "route": "konfirmasi-video-hoaks-g-anak-krakatau-tanggal-4-juli-2026",
    "letter_number": "1159.Lap/GL.03/BGL/2026",
    "content": "<p style=\"text-align: justify;\">&emsp;&emsp;Anak Krakatau merupakan gunungapi aktif tipe A di perairan Selat Sunda, yang secara administrasi masuk kedalam wilayah Kabupaten Lampung Selatan, Provinsi Lampung. Meskipun demikian, pengamatan Gunungapi Anak Krakatau dilakukan melalui 2 pos pengamatan gun... [4032 chars trimmed]",
    "date": "2026-07-04T18:31:00Z",
    "author": "Muhamad Ryan Nuary Firdaus",
    "status": 1,
    "hit": 5,
    "volcano": {
      "code": "KRA",
      "name": "Anak Krakatau"
    },
    "categories": [
      "Gunung Api"
    ],
    "tags": [
      "Hasil Pemantauan dan Penyelidikan",
      "Evaluasi Bulanan",
      "... 4 more item(s) trimmed"
    ],
    "documents": [
      {
        "name": "1159 Lap GL-03BGL2026_Hoaks Gunung Anak Krakatau.pdf",
        "url": "https://vsi.esdm.go.id/data/api/files/f692465a-f7b2-469b-86ec-a2f3b51a5770",
        "caption": null
      }
    ],
    "maps": [
      {
        "name": "KRB GAK(1).png",
        "url": "https://vsi.esdm.go.id/data/api/files/74fd5ea9-cbcd-4da7-818a-f5f2718983f0",
        "caption": "Peta Kawasan Rawan Bencana G. Anak Krakatau, Lampung"
      }
    ],
    "images": [
      {
        "name": "Visual Lava93.png",
        "url": "https://vsi.esdm.go.id/data/api/files/3caccee8-1c06-4673-acca-f8b0c98b8d75",
        "caption": "Erupsi Gunungapi Anak Krakatau, Lampung pada hari Jumat, 03 Juli 2026, pukul 11:50 WIB dengan tinggi kolom abu teramati ± 200 m di atas puncak (± 357 m di atas permukaan laut). Kolom abu teramati berwarna kelabu hingga coklat dengan intensitas sedang hingga tebal ke arah barat dan barat laut. Erupsi... [78 chars trimmed]"
      },
      {
        "name": "Visual sertung selatan.png",
        "url": "https://vsi.esdm.go.id/data/api/files/da57008a-22df-4bc4-80e7-e894d544b694",
        "caption": "Erupsi Gunungapi Anak Krakatau, Lampung pada tanggal 02 Juli 2026 pukul 14:05 WIB dengan tinggi kolom abu teramati ± 200 m di atas puncak (± 357 m di atas permukaan laut). Kolom abu teramati berwarna kelabu hingga hitam dengan intensitas tebal condong ke arah barat laut"
      }
    ],
    "thumbnail": "https://vsi.esdm.go.id/data/api/files/74fd5ea9-cbcd-4da7-818a-f5f2718983f0",
    "detail_url": "https://vsi.esdm.go.id/press-release/konfirmasi-video-hoaks-g-anak-krakatau-tanggal-4-juli-2026"
  }
}
```

#### Daftar Gunung Api Aktif

```
GET {{url}}/api/v2/volcano/list
```

Use this endpoint to get basic volcano data such as volcano `code`, `name`, and location coordinates.

The response is a plain JSON **array** (no `data` wrapper, no pagination), one item per volcano.

---

###### Responses

| Key | Overview | Value |
|---|---|---|
| ga_code | Volcano code | `string` |
| ga_nama_gapi | Volcano name | `string` |
| ga_kab_gapi | Volcano's regency | `string` |
| ga_prov_gapi | Volcano's province | `string` |
| ga_koter_gapi | Nearest city/regency to the volcano | `string` |
| ga_elev_gapi | Volcano elevation, meters above sea level | `float` |
| ga_lat_gapi | Volcano latitude | `float` |
| ga_lon_gapi | Volcano longitude | `float` |
| ga_status | Volcano activity level, `1` (lowest) to `4` (highest). See Tingkat Aktivitas Gunung Api[](https://magma.esdm.go.id/v1/edukasi/tingkat-aktivitas-gunung-api) | `int` |
| has_vona | Whether the volcano has VONA information | `boolean` |
| url | URL to the volcano's activity report list (**Laporan Aktivitas per Gunung Api**) | `string` |
| smithsonian_id | Volcano ID on the Smithsonian Global Volcanism Program; use it with CAP **VONA by Volcano** | `int` |
| since.date | Date this activity level was last set | `date:Y-m-d` |
| since.timezone_type | UTC offset of the volcano's time zone, in hours: `7` (WIB), `8` (WITA), `9` (WIT) | `int` |
| since.timezone | Time zone of the volcano (for the since.date field), e.g. `Asia/Jakarta`, `Asia/Makassar`, `Asia/Jayapura` | `string` |

**Example: Response - Daftar Gunung Api Aktif** (200 OK)

```json
[
  {
    "ga_code": "AGU",
    "smithsonian_id": 264020,
    "ga_nama_gapi": "Agung",
    "ga_kab_gapi": "Karangasem",
    "ga_prov_gapi": "Bali",
    "ga_koter_gapi": "Karangasem",
    "ga_elev_gapi": 3142,
    "ga_lon_gapi": 115.508,
    "ga_lat_gapi": -8.342,
    "ga_status": 1,
    "has_vona": false,
    "url": "https://vsi.esdm.go.id/data/api/v2/volcano/var/AGU",
    "since": {
      "date": "2026-07-14",
      "timezone_type": 8,
      "timezone": "Asia/Makassar"
    }
  },
  {
    "ga_code": "AMB",
    "smithsonian_id": 266020,
    "ga_nama_gapi": "Ambang",
    "ga_kab_gapi": "Kotamobagu",
    "ga_prov_gapi": "Sulawesi Utara",
    "ga_koter_gapi": "Kotamobagu",
    "ga_elev_gapi": 1795,
    "ga_lon_gapi": 124.42,
    "ga_lat_gapi": 0.75,
    "ga_status": 1,
    "has_vona": false,
    "url": "https://vsi.esdm.go.id/data/api/v2/volcano/var/AMB",
    "since": {
      "date": "2026-07-14",
      "timezone_type": 8,
      "timezone": "Asia/Makassar"
    }
  },
  "... 67 more item(s) trimmed"
]
```

#### Tingkat Aktivitas Gunung Api

```
GET {{url}}/api/v2/volcano/list/status
```

Shows current volcano activity level information.

Legacy path : /api/v1/home/gunung-api/status

---

###### Response

| Key | Overview | Value |
|---|---|---|
| url | URL to the MAGMA Indonesia page for current volcano activity levels | `string` |
| latest | Current volcano activity levels, one entry per level | `array` |
| latest[].level | Volcano activity level, `1` (lowest) to `4` (highest) | `int` |
| latest[].status | Activity level label, e.g. `Level I (Normal)`, `Level II (Waspada)`, `Level III (Siaga)`, `Level IV (Awas)` | `string` |
| latest[].jumlah | Number of volcanoes at this activity level | `int` |
| latest[].daftar_gunungapi | Names of the volcanoes at this activity level | `array` of `string` |

**Example: Response - Tingkat Aktivitas Gunung Api** (200 OK)

```json
{
  "url": "https://vsi.esdm.go.id",
  "latest": [
    {
      "level": 1,
      "status": "Level I (Normal)",
      "jumlah": 43,
      "daftar_gunungapi": [
        "Agung",
        "Ambang",
        "... 41 more item(s) trimmed"
      ]
    },
    {
      "level": 2,
      "status": "Level II (Waspada)",
      "jumlah": 22,
      "daftar_gunungapi": [
        "Awu",
        "Banda Api",
        "... 20 more item(s) trimmed"
      ]
    },
    "... 2 more item(s) trimmed"
  ]
}
```

#### Tingkat Aktivitas Gunung Api dan Tanggal Berlaku

```
GET {{url}}/api/v2/volcano/list/status-date
```

Shows current volcano activity level information, with the date each volcano's level took effect. Also viewable at [MAGMA Indonesia - Tingkat Aktivitas](https://magma.esdm.go.id/v1/gunung-api/tingkat-aktivitas).

Legacy path : /api/v1/home/gunung-api/status-date

---

###### Response

| Key | Overview | Value |
|---|---|---|
| url | URL to the MAGMA Indonesia page for current volcano activity levels | `string` |
| latest | Current volcano activity levels. Always 4 entries, one per level (a level with no volcano has `jumlah` `0` and an empty list) | `array` |
| latest[].level | Volcano activity level, `1` (lowest) to `4` (highest) | `int` |
| latest[].status | Activity level label, e.g. `Level I (Normal)`, `Level II (Waspada)`, `Level III (Siaga)`, `Level IV (Awas)` | `string` |
| latest[].jumlah | Number of volcanoes at this activity level | `int` |
| latest[].daftar_gunungapi | Volcanoes at this activity level | `array` |
| latest[].daftar_gunungapi[].name | Volcano name | `string` |
| latest[].daftar_gunungapi[].date | Date this level took effect, e.g. `2026-12-07` | `date:Y-m-d` |

**Example: Response - Tingkat Aktivitas Gunung Api dan Tanggal Berlaku** (200 OK)

```json
{
  "url": "https://vsi.esdm.go.id",
  "latest": [
    {
      "level": 1,
      "status": "Level I (Normal)",
      "jumlah": 43,
      "daftar_gunungapi": [
        {
          "name": "Agung",
          "date": "2026-07-14"
        },
        {
          "name": "Ambang",
          "date": "2026-07-14"
        },
        "... 41 more item(s) trimmed"
      ]
    },
    {
      "level": 2,
      "status": "Level II (Waspada)",
      "jumlah": 22,
      "daftar_gunungapi": [
        {
          "name": "Awu",
          "date": "2026-07-14"
        },
        {
          "name": "Banda Api",
          "date": "2026-07-14"
        },
        "... 20 more item(s) trimmed"
      ]
    },
    "... 2 more item(s) trimmed"
  ]
}
```

#### Highlights

```
GET {{url}}/api/v2/home/esdm
```

Shows the latest geological hazard information: volcano activity levels, the latest ground-movement response and the latest earthquake.

`gunung_api` keeps a legacy wrapper (`headers`, `original`, `exception`) for compatibility with existing ESDM clients; the level list itself is in `gunung_api.original`.

---

###### Response

| Key | Overview | Value |
|---|---|---|
| gunung_api | Volcano activity levels, legacy wrapper | `object` |
| gunung_api.headers | Legacy field, always an empty object `{}` | `object` |
| gunung_api.exception | Legacy field, always `null` | `null` |
| gunung_api.original | One entry per activity level | `array` |
| gunung_api.original[].level | Volcano activity level, `1` (lowest) to `4` (highest) | `int` |
| gunung_api.original[].status | Activity level label, e.g. `Level I (Normal)`, `Level II (Waspada)`, `Level III (Siaga)`, `Level IV (Awas)` | `string` |
| gunung_api.original[].jumlah | Number of volcanoes at this activity level | `int` |
| gunung_api.original[].daftar_gunungapi | Volcanoes at this activity level | `array` |
| gunung_api.original[].daftar_gunungapi[].name | Volcano name | `string` |
| gunung_api.original[].daftar_gunungapi[].date | Date this level took effect, **day first**, e.g. `07-12-2026` | `date:d-m-Y` |
| gerakan_tanah | Latest ground-movement response; `null` when none | `object\|null` |
| gerakan_tanah.lokasi | Title of the latest ground-movement response, with location | `string` |
| gerakan_tanah.date | Event date and time | `datetime:Y-m-d H:i:s` |
| gerakan_tanah.url | Link to the event detail page | `string` |
| gerakan_tanah.zone | Time zone; always `WIB` | `string` |
| gempa_bumi | Latest earthquake; `null` when none | `object\|null` |
| gempa_bumi.lokasi | Earthquake area and magnitude, e.g. `MALUKUBRTDAYA, 5.4SR` | `string` |
| gempa_bumi.date | Event date and time | `datetime:Y-m-d H:i:s` |
| gempa_bumi.url | Link to the earthquake studies page | `string` |
| gempa_bumi.zone | Time zone; always `WIB` | `string` |

**Example: Response - Highlights** (200 OK)

```json
{
  "gunung_api": {
    "exception": null,
    "headers": {},
    "original": [
      {
        "level": 1,
        "status": "Level I (Normal)",
        "jumlah": 43,
        "daftar_gunungapi": [
          {
            "name": "Agung",
            "date": "14-07-2026"
          },
          {
            "name": "Ambang",
            "date": "14-07-2026"
          },
          "... 41 more item(s) trimmed"
        ]
      },
      {
        "level": 2,
        "status": "Level II (Waspada)",
        "jumlah": 22,
        "daftar_gunungapi": [
          {
            "name": "Awu",
            "date": "14-07-2026"
          },
          {
            "name": "Banda Api",
            "date": "14-07-2026"
          },
          "... 20 more item(s) trimmed"
        ]
      },
      "... 2 more item(s) trimmed"
    ]
  },
  "gerakan_tanah": {
    "lokasi": "Laporan Penyelidikan Gerakan Tanah di Kecamatan Talaga, Kabupaten Majalengka, Provinsi Jawa Barat",
    "date": "2026-04-18 10:09:00",
    "url": "https://vsi.esdm.go.id/tanggapan-kejadian/laporan-penyelidikan-gerakan-tanah-di-kecamatan-talaga-kabupaten-majalengka-provinsi-jawa-barat",
    "zone": "WIB"
  },
  "gempa_bumi": {
    "lokasi": "TAHUNA-KEP.SANGIHE-SULUT, 6.2SR",
    "date": "2026-07-15 05:49:37",
    "url": "https://vsi.esdm.go.id/kajian-kejadian",
    "zone": "WIB"
  }
}
```

### Gunung Api

Everything about Indonesia's active volcanoes: the reference volcano list and activity levels (see **Status dan Informasi**), plus five sub-folders:

- **VAR** — periodic activity reports (24h/6h cadence)
- **VEN** — individual eruption events
- **VONA** — aviation ash-cloud warnings
- **Visual** — CCTV/IRCAM/Thermal camera feeds
- **Seismik** — helicorder (seismograph drum) images

#### VAR (Volcano Activity Report)

Contains: **Daftar Laporan**, **Laporan Aktivitas per Gunung Api**, **Laporan Aktivitas by Code dan Noticenumber**, **Cari Laporan**

Periodic volcano activity reports. Cadence depends on the volcano's current activity level: a 24-hour report for Level I (Normal) and Level II (Waspada), a 6-hour report for Level III (Siaga) and Level IV (Awas). Each report covers the volcano's name and coordinates, activity level, visual monitoring, seismic activity, climatology, and a recommendation. Endpoints cover the latest report per volcano, a volcano's report history, a single report by code + notice number, and a date-range search.

##### Daftar Laporan

```
GET {{url}}/api/v2/volcano/var
```

Gets the latest activity report (Volcano Activity Report) for every volcano in Indonesia — one latest report per volcano.

Legacy path : /api/v1/magma-var

###### Response

The response is a plain JSON **array** (no `data` wrapper, no pagination), one item per volcano.

| Key | Overview | Value |
|---|---|---|
| gunung_api.code | Volcano code | `string` |
| gunung_api.nama | Volcano name | `string` |
| gunung_api.deskripsi | Volcano description | `string` |
| gunung_api.status | Volcano activity level, `1` (Normal) to `4` (Awas) | `int` |
| gunung_api.koordinat.latitude / .longitude | Volcano coordinates | `float` |
| gunung_api.elevation | Volcano elevation (masl) | `float` |
| laporan_terakhir.noticenumber | Report notice number; use it with **Laporan Aktivitas by Code dan Noticenumber** | `string` |
| laporan_terakhir.tanggal | Report date | `date:Y-m-d` |
| laporan_terakhir.dibuat_oleh | Reporter name | `string` |
| laporan_terakhir.visual.deskripsi | Visual description (visibility + smoke) | `string` |
| laporan_terakhir.visual.lainnya | Other visual information | `string` |
| laporan_terakhir.visual.foto | Visual observation photo URL | `string\|null` |
| laporan_terakhir.klimatologi.deskripsi | Climatology description | `string` |
| laporan_terakhir.gempa.deskripsi | Seismicity descriptions | `array<string>` |
| laporan_terakhir.gempa.grafik | Seismicity chart image URL; empty string `""` when there is no chart (currently the case for all reports) | `string` |
| laporan_terakhir.rekomendasi | Recommendation | `string` |
| url | API URL of this report (**Laporan Aktivitas by Code dan Noticenumber**) | `string` |
| share.url | URL to the MAGMA Indonesia page for this report, for social sharing | `string` |
| share.description | Report summary, for social sharing | `string` |
| share.photo | Photo URL for social sharing (same as `laporan_terakhir.visual.foto`) | `string\|null` |

**Example: Response - Daftar Laporan** (200 OK)

```json
[
  {
    "gunung_api": {
      "code": "LEW",
      "nama": "Ili Lewotolok",
      "deskripsi": "Terletak di Kab/Kota Larantuka, Nusa Tenggara Timur dengan posisi geografis di Latitude -8.272°LU, Longitude 123.505°BT dan memiliki ketinggian 1423.0 mdpl",
      "status": 2,
      "koordinat": {
        "latitude": -8.272,
        "longitude": 123.505
      },
      "elevation": 1423.0
    },
    "laporan_terakhir": {
      "noticenumber": "202612042400",
      "tanggal": "2026-12-04",
      "dibuat_oleh": "Yeremias Kristianto Pugel, A.Md.",
      "visual": {
        "deskripsi": "Gunung api terlihat jelas hingga tertutup Kabut 0-III.  Teramati asap kawah utama berwarna putih dengan intensitas sedang hingga tebal tinggi sekitar 20-100 meter dari puncak. ",
        "lainnya": "Nihil ",
        "foto": "https://magma.vsi.esdm.go.id/img/ga/LEW/LEW202612042400.png"
      },
      "klimatologi": {
        "deskripsi": "Cuaca cerah hingga hujan, angin lemah hingga sedang ke arah barat dan barat laut. Suhu udara sekitar 25.0-31.0&deg;C. "
      },
      "gempa": {
        "deskripsi": [
          "21 kali gempa Hembusan dengan amplitudo 7.8-29.0 mm dan lama gempa 20.0-54.0 detik. ",
          "3 kali gempa Tektonik Jauh dengan amplitudo 5.8-39.0 mm, S-P 18.0-26.0 detik dan lama gempa 65.0-85.0 detik. ",
          "... 5 more item(s) trimmed"
        ],
        "grafik": ""
      },
      "rekomendasi": "1. Masyarakat di sekitar G. Ili Lewotolok maupun pengunjung/pendaki/wisatawan agar tidak memasuki dan tidak melakukan aktivitas di dalam wilayah radius 2 km dan 3 km sektor selatan dan tenggara dari pusat aktivitas G. Ili Lewotolok.\n\n2. Mewaspadai potensi ancaman bahaya guguran/longsoran lava dan aw... [983 chars trimmed]"
    },
    "url": "https://vsi.esdm.go.id/data/api/v2/volcano/var/LEW/202612042400",
    "share": {
      "url": "https://magma.esdm.go.id/volcano/activity-report/c61a115d-494e-4d7c-8edf-c5cef5c91f21/detail",
      "description": "Laporan 24 Jam Aktivitas Gunung Api Ili Lewotolok. Tanggal 2026-12-04 pukul 00:00-24:00 WITA. https://magma.esdm.go.id/volcano/activity-report/c61a115d-494e-4d7c-8edf-c5cef5c91f21/detail",
      "photo": "https://magma.vsi.esdm.go.id/img/ga/LEW/LEW202612042400.png"
    }
  },
  {
    "gunung_api": {
      "code": "CER",
      "nama": "Ciremai",
      "deskripsi": "Terletak di Kab/Kota Kuningan, Jawa Barat dengan posisi geografis di Latitude -6.892°LU, Longitude 108.4°BT dan memiliki ketinggian 3078.0 mdpl",
      "status": 1,
      "koordinat": {
        "latitude": -6.892,
        "longitude": 108.4
      },
      "elevation": 3078.0
    },
    "laporan_terakhir": {
      "noticenumber": "202612042400",
      "tanggal": "2026-12-04",
      "dibuat_oleh": "Jajat Sudrajat, A.Md.",
      "visual": {
        "deskripsi": "Gunung api terlihat jelas hingga tertutup Kabut 0-III.  Asap kawah nihil. ",
        "lainnya": "Nihil",
        "foto": "https://magma.vsi.esdm.go.id/img/ga/CER/CER202612042400.png"
      },
      "klimatologi": {
        "deskripsi": "Cuaca cerah hingga hujan, angin lemah ke arah utara dan timur laut. Suhu udara sekitar 22.0-35.0&deg;C. "
      },
      "gempa": {
        "deskripsi": [
          "1 kali gempa Tektonik Lokal dengan amplitudo 2.5 mm, S-P 3.36 detik dan lama gempa 18.0 detik. ",
          "2 kali gempa Tektonik Jauh dengan amplitudo 1.5-12.0 mm, S-P 21.06 detik dan lama gempa 41.0-70.0 detik. ",
          "... 2 more item(s) trimmed"
        ],
        "grafik": ""
      },
      "rekomendasi": "Masyarakat dan pengunjung/wisatawan agar tidak turun ke dasar kawah, dan hanya dapat beraktivitas di sepanjang bibir kawah dengan waktu yang tidak terlalu lama, terkait dengan potensi bahaya gas vulkanik konsentrasi tinggi"
    },
    "url": "https://vsi.esdm.go.id/data/api/v2/volcano/var/CER/202612042400",
    "share": {
      "url": "https://magma.esdm.go.id/volcano/activity-report/e73c8022-7047-45d9-92fd-19e55d8f6a40/detail",
      "description": "Laporan 24 Jam Aktivitas Gunung Api Ciremai. Tanggal 2026-12-04 pukul 00:00-24:00 WIB. https://magma.esdm.go.id/volcano/activity-report/e73c8022-7047-45d9-92fd-19e55d8f6a40/detail",
      "photo": "https://magma.vsi.esdm.go.id/img/ga/CER/CER202612042400.png"
    }
  },
  "... 67 more item(s) trimmed"
]
```

##### Laporan Aktivitas per Gunung Api

```
GET {{url}}/api/v2/volcano/var/:code
```

This endpoint is used to view a volcano's activity reports (VAR) by volcano code, newest first.

Legacy path : /api/v1/magma-var/{code}

###### URL variable

| Key | Overview | Value |
|---|---|---|
| code | Volcano code, e.g. `KRA` | `string` |

###### Parameters

| Key | Overview | Value |
|---|---|---|
| page | Page number | `int`, optional, default `1` |

Response has the same shape as one item in **Daftar Laporan**, wrapped in pagination (`data`, `links`, `meta`).

**Example: Response - Laporan Aktivitas per Gunung Api** (200 OK)

```json
{
  "data": [
    {
      "gunung_api": {
        "code": "KRA",
        "nama": "Anak Krakatau",
        "deskripsi": "Terletak di Kab/Kota KABUPATEN LAMPUNG SELATAN, Lampung dengan posisi geografis di Latitude -6.102°LU, Longitude 105.423°BT dan memiliki ketinggian 157.0 mdpl",
        "status": 2,
        "koordinat": {
          "latitude": -6.102,
          "longitude": 105.423
        },
        "elevation": 157.0
      },
      "laporan_terakhir": {
        "noticenumber": "202612042400",
        "tanggal": "2026-12-04",
        "dibuat_oleh": "Amri Puji Hidayatul Muslikhin",
        "visual": {
          "deskripsi": "Gunung api terlihat jelas hingga tertutup Kabut 0-III.  Asap kawah tidak teramati. ",
          "lainnya": "Nihil",
          "foto": "https://magma.vsi.esdm.go.id/img/ga/KRA/KRA202612042400.png"
        },
        "klimatologi": {
          "deskripsi": "Cuaca cerah hingga berawan, angin lemah hingga sedang ke arah utara dan timur laut. Suhu udara sekitar 26.7-32.5&deg;C. Kelembaban 70.0-86.0%. "
        },
        "gempa": {
          "deskripsi": [
            "1 kali gempa Low Frequency dengan amplitudo 8.0 mm dan lama gempa 11.0 detik. ",
            "1 kali gempa Vulkanik Dangkal dengan amplitudo 32.0 mm dan lama gempa 10.0 detik. ",
            "... 2 more item(s) trimmed"
          ],
          "grafik": ""
        },
        "rekomendasi": "1. Masyarakat di sekitar Gunungapi Anak Krakatau dan pengunjung/wisatawan/pendaki tidak diperbolehkan memasuki dan melakukan kegiatan di dalam wilayah radius 2 km dari pusat erupsi Anak Krakatau. \r\n2. Masyarakat di sekitar Gunungapi Anak Krakatau dan pengunjung/wisatawan tidak diperbolehkan memasuki... [910 chars trimmed]"
      },
      "url": "https://vsi.esdm.go.id/data/api/v2/volcano/var/KRA/KRA/202612042400",
      "share": {
        "url": "https://magma.esdm.go.id/volcano/activity-report/0b1f5d40-6740-4529-93a3-dcaa2a040ced/detail",
        "description": "Laporan 24 Jam Aktivitas Gunung Api Anak Krakatau. Tanggal 2026-12-04 pukul 00:00-24:00 WIB. https://magma.esdm.go.id/volcano/activity-report/0b1f5d40-6740-4529-93a3-dcaa2a040ced/detail",
        "photo": "https://magma.vsi.esdm.go.id/img/ga/KRA/KRA202612042400.png"
      }
    },
    {
      "gunung_api": {
        "code": "KRA",
        "nama": "Anak Krakatau",
        "deskripsi": "Terletak di Kab/Kota KABUPATEN LAMPUNG SELATAN, Lampung dengan posisi geografis di Latitude -6.102°LU, Longitude 105.423°BT dan memiliki ketinggian 157.0 mdpl",
        "status": 2,
        "koordinat": {
          "latitude": -6.102,
          "longitude": 105.423
        },
        "elevation": 157.0
      },
      "laporan_terakhir": {
        "noticenumber": "202612032400",
        "tanggal": "2026-12-03",
        "dibuat_oleh": "Gregorius Reza Alun Samudra",
        "visual": {
          "deskripsi": "Gunung api terlihat jelas hingga tertutup Kabut 0-III.  Asap kawah tidak teramati. ",
          "lainnya": "NIHIL",
          "foto": "https://magma.vsi.esdm.go.id/img/ga/KRA/KRA202612032400.png"
        },
        "klimatologi": {
          "deskripsi": "Cuaca cerah hingga hujan, angin lemah hingga sedang ke arah utara. Suhu udara sekitar 26.6-32.2&deg;C. Kelembaban 74.0-87.0%. "
        },
        "gempa": {
          "deskripsi": [
            "1 kali gempa Tremor Menerus dengan amplitudo 1.0-11.0 mm, dominan 3.0 mm. ",
            "1 kali gempa Low Frequency dengan amplitudo 20.0 mm dan lama gempa 6.0 detik. ",
            "... 3 more item(s) trimmed"
          ],
          "grafik": ""
        },
        "rekomendasi": "1. Masyarakat di sekitar Gunungapi Anak Krakatau dan pengunjung/wisatawan/pendaki tidak diperbolehkan memasuki dan melakukan kegiatan di dalam wilayah radius 2 km dari pusat erupsi Anak Krakatau. \r\n2. Masyarakat di sekitar Gunungapi Anak Krakatau dan pengunjung/wisatawan tidak diperbolehkan memasuki... [910 chars trimmed]"
      },
      "url": "https://vsi.esdm.go.id/data/api/v2/volcano/var/KRA/KRA/202612032400",
      "share": {
        "url": "https://magma.esdm.go.id/volcano/activity-report/d72af5ac-6de6-464a-8ec2-709510d6ad99/detail",
        "description": "Laporan 24 Jam Aktivitas Gunung Api Anak Krakatau. Tanggal 2026-12-03 pukul 00:00-24:00 WIB. https://magma.esdm.go.id/volcano/activity-report/d72af5ac-6de6-464a-8ec2-709510d6ad99/detail",
        "photo": "https://magma.vsi.esdm.go.id/img/ga/KRA/KRA202612032400.png"
      }
    },
    "... 13 more item(s) trimmed"
  ],
  "links": {
    "first": "https://vsi.esdm.go.id/data/api/v2/volcano/var/KRA?page=1",
    "last": "https://vsi.esdm.go.id/data/api/v2/volcano/var/KRA?page=411",
    "prev": null,
    "next": "https://vsi.esdm.go.id/data/api/v2/volcano/var/KRA?page=2"
  },
  "meta": {
    "from": 1,
    "path": "https://vsi.esdm.go.id/data/api/v2/volcano/var/KRA",
    "to": 15,
    "total": 6156,
    "current_page": 1,
    "last_page": 411,
    "per_page": 15
  }
}
```

##### Laporan Aktivitas by Code dan Noticenumber

```
GET {{url}}/api/v2/volcano/var/:code/:noticenumber
```

This endpoint is used to view a single activity report (VAR) by volcano code and that report's notice number.

Legacy path : /api/v1/magma-var/{code}/{noticenumber}

###### URL variable

| Key | Overview | Value |
|---|---|---|
| code | Volcano code | `string` |
| noticenumber | Report notice number (field `laporan_terakhir.noticenumber`) | `string` |

Response has the same shape as one item in **Daftar Laporan**.

###### Errors

404 if the code + noticenumber combination is not found.

**Example: Response - Laporan Aktivitas by Code dan Noticenumber** (200 OK)

```json
{
  "gunung_api": {
    "code": "KRA",
    "nama": "Anak Krakatau",
    "deskripsi": "Terletak di Kab/Kota KABUPATEN LAMPUNG SELATAN, Lampung dengan posisi geografis di Latitude -6.102°LU, Longitude 105.423°BT dan memiliki ketinggian 157.0 mdpl",
    "status": 3,
    "koordinat": {
      "latitude": -6.102,
      "longitude": 105.423
    },
    "elevation": 157.0
  },
  "laporan_terakhir": {
    "noticenumber": "202607141200",
    "tanggal": "2026-07-14",
    "dibuat_oleh": "Deny Mardiono, A.Md.",
    "visual": {
      "deskripsi": "Gunung api terlihat jelas hingga tertutup Kabut 0-III.  Teramati asap kawah utama berwarna putih dengan intensitas tipis tinggi sekitar 10-50 meter dari puncak. ",
      "lainnya": "Ombak laut tenang",
      "foto": "https://magma.vsi.esdm.go.id/img/ga/KRA/KRA202607141200.png"
    },
    "klimatologi": {
      "deskripsi": "Cuaca berawan, angin lemah ke arah barat. Suhu udara sekitar 28.0-31.0&deg;C. "
    },
    "gempa": {
      "deskripsi": [
        "4 kali gempa Hembusan dengan amplitudo 7.0-19.0 mm dan lama gempa 25.0-47.0 detik. ",
        "1 kali gempa Tremor Menerus dengan amplitudo 1.0-18.0 mm, dominan 3.0 mm. "
      ],
      "grafik": ""
    },
    "rekomendasi": "Masyarakat/pengunjung/wisatawan/pendaki tidak mendekati G. Anak Krakatau atau beraktivitas dalam radius 3 km dari kawah aktif."
  },
  "url": "https://vsi.esdm.go.id/data/api/v2/volcano/var/KRA/202607141200/KRA/202607141200",
  "share": {
    "url": "https://magma.esdm.go.id/volcano/activity-report/08793a33-c738-4dee-b326-b29fa3eabb49/detail",
    "description": "Laporan 6 Jam Aktivitas Gunung Api Anak Krakatau. Tanggal 2026-07-14 pukul 12:00-18:00 WIB. https://magma.esdm.go.id/volcano/activity-report/08793a33-c738-4dee-b326-b29fa3eabb49/detail",
    "photo": "https://magma.vsi.esdm.go.id/img/ga/KRA/KRA202607141200.png"
  }
}
```

##### Cari Laporan

```
GET {{url}}/api/v2/volcano/var/filter?code=KRA&start_date=2026-07-01&end_date=2026-07-13
```

This endpoint is used to search a volcano's activity reports (VAR) within a date range.

Legacy path : /api/v1/magma-var/filter

###### Parameters

| Key | Overview | Value |
|---|---|---|
| code | Volcano code | `string`, required |
| start_date | Search start date | `date:YYYY-MM-DD`, optional — minimum `2015-05-01`, cannot be after today |
| end_date | Search end date | `date:YYYY-MM-DD`, optional — must be ≥ start_date, cannot be after today |
| page | Page number, starting at 1. Each page contains up to 15 reports. | `int`, optional, default `1` |

###### Response

Each item in `data` has the same shape as one item in **Daftar Laporan**.

**Note:** this endpoint keeps the legacy *flat* pagination format — the page info sits at the top level next to `data`, not inside `links` / `meta` like the other list endpoints.

| Key | Overview | Value |
|---|---|---|
| data | Matching reports, newest first | `array` |
| current_page | Current page | `int` |
| from / to | Index of the first / last item on the current page | `int` |
| last_page | Last page number | `int` |
| per_page | Items per page | `int` |
| total | Total item count | `int` |
| path | API link for this endpoint, without query | `string` |
| first_page_url / last_page_url | Link to the first / last page | `string` |
| prev_page_url / next_page_url | Link to the previous / next page; `null` when there is none | `string\|null` |

**Example: Response - Cari Laporan** (200 OK)

```json
{
  "data": [
    {
      "gunung_api": {
        "code": "KRA",
        "nama": "Anak Krakatau",
        "deskripsi": "Terletak di Kab/Kota KABUPATEN LAMPUNG SELATAN, Lampung dengan posisi geografis di Latitude -6.102°LU, Longitude 105.423°BT dan memiliki ketinggian 157.0 mdpl",
        "status": 3,
        "koordinat": {
          "latitude": -6.102,
          "longitude": 105.423
        },
        "elevation": 157.0
      },
      "laporan_terakhir": {
        "noticenumber": "202607141200",
        "tanggal": "2026-07-14",
        "dibuat_oleh": "Deny Mardiono, A.Md.",
        "visual": {
          "deskripsi": "Gunung api terlihat jelas hingga tertutup Kabut 0-III.  Teramati asap kawah utama berwarna putih dengan intensitas tipis tinggi sekitar 10-50 meter dari puncak. ",
          "lainnya": "Ombak laut tenang",
          "foto": "https://magma.vsi.esdm.go.id/img/ga/KRA/KRA202607141200.png"
        },
        "klimatologi": {
          "deskripsi": "Cuaca berawan, angin lemah ke arah barat. Suhu udara sekitar 28.0-31.0&deg;C. "
        },
        "gempa": {
          "deskripsi": [
            "4 kali gempa Hembusan dengan amplitudo 7.0-19.0 mm dan lama gempa 25.0-47.0 detik. ",
            "1 kali gempa Tremor Menerus dengan amplitudo 1.0-18.0 mm, dominan 3.0 mm. "
          ],
          "grafik": ""
        },
        "rekomendasi": "Masyarakat/pengunjung/wisatawan/pendaki tidak mendekati G. Anak Krakatau atau beraktivitas dalam radius 3 km dari kawah aktif."
      },
      "url": "https://vsi.esdm.go.id/data/api/v2/volcano/var/filter/KRA/202607141200",
      "share": {
        "url": "https://magma.esdm.go.id/volcano/activity-report/08793a33-c738-4dee-b326-b29fa3eabb49/detail",
        "description": "Laporan 6 Jam Aktivitas Gunung Api Anak Krakatau. Tanggal 2026-07-14 pukul 12:00-18:00 WIB. https://magma.esdm.go.id/volcano/activity-report/08793a33-c738-4dee-b326-b29fa3eabb49/detail",
        "photo": "https://magma.vsi.esdm.go.id/img/ga/KRA/KRA202607141200.png"
      }
    },
    {
      "gunung_api": {
        "code": "KRA",
        "nama": "Anak Krakatau",
        "deskripsi": "Terletak di Kab/Kota KABUPATEN LAMPUNG SELATAN, Lampung dengan posisi geografis di Latitude -6.102°LU, Longitude 105.423°BT dan memiliki ketinggian 157.0 mdpl",
        "status": 3,
        "koordinat": {
          "latitude": -6.102,
          "longitude": 105.423
        },
        "elevation": 157.0
      },
      "laporan_terakhir": {
        "noticenumber": "202607140600",
        "tanggal": "2026-07-14",
        "dibuat_oleh": "Fahrul Roji, A.Md.#Fahrul Roji, A.Md.",
        "visual": {
          "deskripsi": "Gunung api terlihat jelas hingga tertutup Kabut 0-III.  Teramati asap kawah utama berwarna putih dengan intensitas tipis hingga sedang tinggi sekitar 20-50 meter dari puncak. ",
          "lainnya": "Ombak laut tenang",
          "foto": "https://magma.vsi.esdm.go.id/img/ga/KRA/KRA202607140600.png"
        },
        "klimatologi": {
          "deskripsi": "Cuaca cerah hingga berawan, angin lemah ke arah barat. Suhu udara sekitar 26.0-30.0&deg;C. Kelembaban 65.0-81.0%. "
        },
        "gempa": {
          "deskripsi": [
            "6 kali gempa Hembusan dengan amplitudo 13.0-17.0 mm dan lama gempa 14.0-37.0 detik. ",
            "4 kali gempa Hybrid/Fase Banyak dengan amplitudo 11.0-25.0 mm, S-P tidak teramati dan lama gempa 12.0-17.0 detik. ",
            "... 1 more item(s) trimmed"
          ],
          "grafik": ""
        },
        "rekomendasi": "Masyarakat/pengunjung/wisatawan/pendaki tidak mendekati G. Anak Krakatau atau beraktivitas dalam radius 3 km dari kawah aktif."
      },
      "url": "https://vsi.esdm.go.id/data/api/v2/volcano/var/filter/KRA/202607140600",
      "share": {
        "url": "https://magma.esdm.go.id/volcano/activity-report/1a8a1640-b702-4dd0-9f84-bc78dea5be6c/detail",
        "description": "Laporan 6 Jam Aktivitas Gunung Api Anak Krakatau. Tanggal 2026-07-14 pukul 06:00-12:00 WIB. https://magma.esdm.go.id/volcano/activity-report/1a8a1640-b702-4dd0-9f84-bc78dea5be6c/detail",
        "photo": "https://magma.vsi.esdm.go.id/img/ga/KRA/KRA202607140600.png"
      }
    },
    "... 13 more item(s) trimmed"
  ],
  "current_page": 1,
  "from": 1,
  "last_page": 5,
  "path": "https://vsi.esdm.go.id/data/api/v2/volcano/var/filter",
  "per_page": 15,
  "to": 15,
  "total": 62,
  "first_page_url": "https://vsi.esdm.go.id/data/api/v2/volcano/var/filter?page=1",
  "last_page_url": "https://vsi.esdm.go.id/data/api/v2/volcano/var/filter?page=5",
  "next_page_url": "https://vsi.esdm.go.id/data/api/v2/volcano/var/filter?page=2",
  "prev_page_url": null
}
```

#### VEN (Volcano Eruption Notice)

Contains: **Daftar Kejadian Letusan**, **Data per Kejadian Letusan**, **Kejadian Letusan Terkini**, **Cari Kejadian Letusan**

Individual eruption events reported by volcano observation posts: coordinates, eruption time, a visual photo (if available), a visual description of the eruption, an instrumental-monitoring description, and a recommendation. Endpoints cover the event list, a single event by id, the latest event across all volcanoes, and a date-range search.

##### Daftar Kejadian Letusan

```
GET {{url}}/api/v2/volcano/ven?page=1
```

This endpoint is used to get the list of eruption events (VEN — Volcano Eruption Notice) reported by volcano observation posts across Indonesia, newest first.

Legacy path : /api/v1/home/gunung-api/informasi-letusan?page=1

###### Parameters

| Key | Overview | Value |
|---|---|---|
| page | Page number, starting at 1. Each page contains up to 15 events. | `int`, optional, default `1` |

###### Response

Response has 3 main keys: `data` (the events, fields below), `links` and `meta`.

| Key | Overview | Value |
|---|---|---|
| links | 4 keys: 1. `first` — first page of data. 2. `last` — last page of data. 3. `prev` — previous page (`null` on the first page). 4. `next` — next page (`null` on the last page). | `object` |
| meta | Additional endpoint info: 1. `current_page` — current page 2. `from` — index of the first item on the current page. 3. `last_page` — last page number 4. `path` — API link for the current page. 5. `per_page` — items per page. 6. `to` — index of the last item on the current page 7. `total` — total item count. | `object` |

Fields inside `data`:

| Key | Overview | Value |
|---|---|---|
| id | Eruption event ID; use it with **Data per Kejadian Letusan** | `string(uuid)` |
| code_ga | Volcano code | `string` |
| nama_gunung_api | Volcano name | `string` |
| latitude / longitude / elevation | Volcano location & elevation | `float` |
| local_date / local_time | Event date & time (volcano's local time), e.g. `2026-12-08` / `19:10` | `date:Y-m-d` / `time:H:i` |
| local_datetime | Formatted local date & time | `datetime:Y-m-d H:i:s` |
| time_zone | Volcano's time zone | `enum:WIB,WITA,WIT` |
| iso_datetime | Event time, ISO 8601 (UTC), e.g. `2026-12-08T12:10:00Z` | `string` |
| foto | Event photo URL (if any) | `string\|null` |
| tingkat_aktivitas | Volcano activity level at the time of the event, e.g. `Level III (Siaga)` | `string` |
| rekomendasi | Recommendation | `string` |
| deskripsi.visual | Visual description of the eruption | `string` |
| deskripsi.instrumental | Instrumental data description | `string` |
| pelapor | Reporter name | `string` |
| share.url | URL to the MAGMA Indonesia page for this event, for social sharing | `string` |
| share.description | Event summary, for social sharing | `string` |
| share.photo | Photo URL for social sharing (same as `foto`) | `string\|null` |

**Example: Response - Daftar Kejadian Letusan** (200 OK)

```json
{
  "data": [
    {
      "id": "1ab9e0cb-575f-490c-b082-2aa1954d4554",
      "code_ga": "SMR",
      "nama_gunung_api": "Semeru",
      "latitude": -8.108,
      "longitude": 112.92,
      "elevation": 3676.0,
      "local_date": "2026-12-05",
      "local_time": "12:39",
      "local_datetime": "2026-12-05 12:39:00",
      "time_zone": "WIB",
      "iso_datetime": "2026-12-05T05:39:00Z",
      "foto": null,
      "tingkat_aktivitas": "Level III (Siaga)",
      "rekomendasi": "Rekomendasi\n1. Tidak melakukan aktivitas apapun di sektor tenggara di sepanjang Besuk Kobokan, sejauh 13 km dari puncak (pusat erupsi). Di luar jarak tersebut, masyarakat tidak melakukan aktivitas pada jarak 500 meter dari tepi sungai (sempadan sungai) di sepanjang Besuk Kobokan karena berpotensi te... [504 chars trimmed]",
      "deskripsi": {
        "visual": "Telah terjadi erupsi G. Semeru,Jawa Timur pada hari Sabtu, 05 Desember 2026, pukul 12:39 WIB. Visual letusan tidak teramati. Letusan ini terekam di seismogram dengan amplitudo maksimum 17.0 mm dan durasi sementara +/- 82.0 detik.",
        "instrumental": "Erupsi ini terekam di seismograf dengan amplitudo maksimum 17.0 mm dan durasi 82.0 detik."
      },
      "pelapor": "Agastya Rajendra",
      "share": {
        "url": "https://magma.esdm.go.id/volcano/eruption-notice/1ab9e0cb-575f-490c-b082-2aa1954d4554/detail",
        "description": "Telah terjadi erupsi G. Semeru,Jawa Timur pada hari Sabtu, 05 Desember 2026, pukul 12:39 WIB. Visual letusan tidak teramati. Letusan ini terekam di seismogram dengan amplitudo maksimum 17.0 mm dan durasi sementara +/- 82.0 detik.",
        "photo": null
      }
    },
    {
      "id": "568ec1d2-d1eb-4bac-a135-37e313be6503",
      "code_ga": "IBU",
      "nama_gunung_api": "Ibu",
      "latitude": 1.488,
      "longitude": 127.63,
      "elevation": 1325.0,
      "local_date": "2026-12-05",
      "local_time": "12:33",
      "local_datetime": "2026-12-05 12:33:00",
      "time_zone": "WIT",
      "iso_datetime": "2026-12-05T03:33:00Z",
      "foto": "https://magma.vsi.esdm.go.id/img/crs/VEN_IBU20261205103523.png",
      "tingkat_aktivitas": "Level II (Waspada)",
      "rekomendasi": "1. Masyarakat di sekitar G. Ibu dan pengunjung/wisatawan agar tidak beraktivitas di dalam radius 2 km dan perluasan sektoral berjarak 3.5 km ke arah bukaan kawah di bagian utara dari kawah aktif G. Ibu.\n2. Jika terjadi hujan abu, masyarakat yang beraktivitas di luar rumah disarankan untuk menggunaka... [834 chars trimmed]",
      "deskripsi": {
        "visual": "Telah terjadi erupsi G. Ibu,Maluku Utara pada hari Sabtu, 05 Desember 2026, pukul 12:33 WIT dengan tinggi kolom abu teramati ± 400 m di atas puncak (± 1725.0 m di atas permukaan laut). Kolom abu teramati berwarna kelabu dengan intensitas tebal ke arah barat. \n\nLetusan ini terekam di seismogram denga... [65 chars trimmed]",
        "instrumental": "Erupsi ini terekam di seismograf dengan amplitudo maksimum 28.0 mm dan durasi 63.0 detik."
      },
      "pelapor": "Richard Chaniago",
      "share": {
        "url": "https://magma.esdm.go.id/volcano/eruption-notice/568ec1d2-d1eb-4bac-a135-37e313be6503/detail",
        "description": "Telah terjadi erupsi G. Ibu,Maluku Utara pada hari Sabtu, 05 Desember 2026, pukul 12:33 WIT dengan tinggi kolom abu teramati ± 400 m di atas puncak (± 1725.0 m di atas permukaan laut). Kolom abu teramati berwarna kelabu dengan intensitas tebal ke arah barat. \n\nLetusan ini terekam di seismogram denga... [65 chars trimmed]",
        "photo": "https://magma.vsi.esdm.go.id/img/crs/VEN_IBU20261205103523.png"
      }
    },
    "... 13 more item(s) trimmed"
  ],
  "links": {
    "first": "https://vsi.esdm.go.id/data/api/v2/volcano/ven?page=1",
    "last": "https://vsi.esdm.go.id/data/api/v2/volcano/ven?page=1447",
    "prev": null,
    "next": "https://vsi.esdm.go.id/data/api/v2/volcano/ven?page=2"
  },
  "meta": {
    "from": 1,
    "path": "https://vsi.esdm.go.id/data/api/v2/volcano/ven",
    "to": 15,
    "total": 21703,
    "current_page": 1,
    "last_page": 1447,
    "per_page": 15
  }
}
```

##### Data per Kejadian Letusan

```
GET {{url}}/api/v2/volcano/ven/:id
```

This endpoint is used to get the detail of a single eruption event (VEN) by ID.

Legacy path : /api/v1/home/gunung-api/informasi-letusan/{id}

###### URL variable

| Key | Overview | Value |
|---|---|---|
| id | Eruption event ID (UUID, field `id` on Daftar Kejadian Letusan) | `string(uuid)` |

Response has the same shape as one item in **Daftar Kejadian Letusan**.

###### Errors

404 if id is not found.

**Example: Response - Data per Kejadian Letusan** (200 OK)

```json
{
  "success": true,
  "data": {
    "id": "c15c0382-667f-47fe-8398-e6d5592a656f",
    "code_ga": "SMR",
    "nama_gunung_api": "Semeru",
    "latitude": -8.108,
    "longitude": 112.92,
    "elevation": 3676.0,
    "local_date": "2026-07-14",
    "local_time": "20:15",
    "local_datetime": "2026-07-14 20:15:00",
    "time_zone": "WIB",
    "iso_datetime": "2026-07-14T13:15:00Z",
    "foto": "https://magma.vsi.esdm.go.id/img/crs/VEN_SMR20260714201423.png",
    "tingkat_aktivitas": "Level III (Siaga)",
    "rekomendasi": "Rekomendasi\n1. Tidak melakukan aktivitas apapun di sektor tenggara di sepanjang Besuk Kobokan, sejauh 13 km dari puncak (pusat erupsi). Di luar jarak tersebut, masyarakat tidak melakukan aktivitas pada jarak 500 meter dari tepi sungai (sempadan sungai) di sepanjang Besuk Kobokan karena berpotensi te... [504 chars trimmed]",
    "deskripsi": {
      "visual": "Telah terjadi erupsi G. Semeru,Jawa Timur pada hari Selasa, 14 Juli 2026, pukul 20:15 WIB dengan tinggi kolom abu teramati ± 1000 m di atas puncak (± 4676.0 m di atas permukaan laut). Kolom abu teramati berwarna putih hingga kelabu dengan intensitas tebal ke arah timur laut dan timur. \n\nLetusan ini ... [93 chars trimmed]",
      "instrumental": "Erupsi ini terekam di seismograf dengan amplitudo maksimum 23.0 mm dan durasi 135.0 detik."
    },
    "pelapor": "Sigit Rian Alfian",
    "share": {
      "url": "https://magma.esdm.go.id/volcano/eruption-notice/c15c0382-667f-47fe-8398-e6d5592a656f/detail",
      "description": "Telah terjadi erupsi G. Semeru,Jawa Timur pada hari Selasa, 14 Juli 2026, pukul 20:15 WIB dengan tinggi kolom abu teramati ± 1000 m di atas puncak (± 4676.0 m di atas permukaan laut). Kolom abu teramati berwarna putih hingga kelabu dengan intensitas tebal ke arah timur laut dan timur. \n\nLetusan ini ... [93 chars trimmed]",
      "photo": "https://magma.vsi.esdm.go.id/img/crs/VEN_SMR20260714201423.png"
    }
  }
}
```

##### Kejadian Letusan Terkini

```
GET {{url}}/api/v2/volcano/ven/latest
```

This endpoint gives the latest reported eruption event (VEN), across all volcanoes in Indonesia.

Legacy path : /api/v1/home/gunung-api/informasi-letusan/latest

Response has the same shape as one item in **Daftar Kejadian Letusan**.

**Example: Response - Kejadian Letusan Terkini** (200 OK)

```json
{
  "success": true,
  "data": {
    "id": "1ab9e0cb-575f-490c-b082-2aa1954d4554",
    "code_ga": "SMR",
    "nama_gunung_api": "Semeru",
    "latitude": -8.108,
    "longitude": 112.92,
    "elevation": 3676.0,
    "local_date": "2026-12-05",
    "local_time": "12:39",
    "local_datetime": "2026-12-05 12:39:00",
    "time_zone": "WIB",
    "iso_datetime": "2026-12-05T05:39:00Z",
    "foto": null,
    "tingkat_aktivitas": "Level III (Siaga)",
    "rekomendasi": "Rekomendasi\n1. Tidak melakukan aktivitas apapun di sektor tenggara di sepanjang Besuk Kobokan, sejauh 13 km dari puncak (pusat erupsi). Di luar jarak tersebut, masyarakat tidak melakukan aktivitas pada jarak 500 meter dari tepi sungai (sempadan sungai) di sepanjang Besuk Kobokan karena berpotensi te... [504 chars trimmed]",
    "deskripsi": {
      "visual": "Telah terjadi erupsi G. Semeru,Jawa Timur pada hari Sabtu, 05 Desember 2026, pukul 12:39 WIB. Visual letusan tidak teramati. Letusan ini terekam di seismogram dengan amplitudo maksimum 17.0 mm dan durasi sementara +/- 82.0 detik.",
      "instrumental": "Erupsi ini terekam di seismograf dengan amplitudo maksimum 17.0 mm dan durasi 82.0 detik."
    },
    "pelapor": "Agastya Rajendra",
    "share": {
      "url": "https://magma.esdm.go.id/volcano/eruption-notice/1ab9e0cb-575f-490c-b082-2aa1954d4554/detail",
      "description": "Telah terjadi erupsi G. Semeru,Jawa Timur pada hari Sabtu, 05 Desember 2026, pukul 12:39 WIB. Visual letusan tidak teramati. Letusan ini terekam di seismogram dengan amplitudo maksimum 17.0 mm dan durasi sementara +/- 82.0 detik.",
      "photo": null
    }
  }
}
```

##### Cari Kejadian Letusan

```
GET {{url}}/api/v2/volcano/ven/filter?code=KRA&start_date=2026-07-01&end_date=2026-07-13
```

This endpoint is used to search a volcano's eruption events (VEN) within a date range.

Legacy path : /api/v1/home/gunung-api/informasi-letusan/filter

###### Parameters

| Key | Overview | Value |
|---|---|---|
| code | Volcano code | `string`, required |
| start_date | Search start date | `date:YYYY-MM-DD`, optional — minimum `2015-05-01`, cannot be after today |
| end_date | Search end date | `date:YYYY-MM-DD`, optional — must be ≥ start_date, cannot be after today |
| page | Page number | `int`, optional, default `1` |

Response has the same shape as **Daftar Kejadian Letusan**, wrapped in pagination.

**Example: Response - Cari Kejadian Letusan** (200 OK)

```json
{
  "data": [
    {
      "id": "7a7a22c4-066a-4871-bd2d-d4239f21754e",
      "code_ga": "KRA",
      "nama_gunung_api": "Anak Krakatau",
      "latitude": -6.102,
      "longitude": 105.423,
      "elevation": 157.0,
      "local_date": "2026-07-11",
      "local_time": "23:34",
      "local_datetime": "2026-07-11 23:34:00",
      "time_zone": "WIB",
      "iso_datetime": "2026-07-11T16:34:00Z",
      "foto": "https://magma.vsi.esdm.go.id/img/crs/VEN_KRA20260711233854.png",
      "tingkat_aktivitas": "Level III (Siaga)",
      "rekomendasi": "Masyarakat/pengunjung/wisatawan/pendaki tidak mendekati G. Anak Krakatau atau beraktivitas dalam radius 3 km dari kawah aktif.",
      "deskripsi": {
        "visual": "Telah terjadi erupsi G. Anak Krakatau,Lampung pada hari Sabtu, 11 Juli 2026, pukul 23:34 WIB. Visual letusan tidak teramati. Letusan ini terekam di seismogram dengan amplitudo maksimum 45.0 mm dan durasi sementara +/- 20.0 detik.",
        "instrumental": "Erupsi ini terekam di seismograf dengan amplitudo maksimum 45.0 mm dan durasi 20.0 detik."
      },
      "pelapor": "Rioboniek Situmorang",
      "share": {
        "url": "https://magma.esdm.go.id/volcano/eruption-notice/7a7a22c4-066a-4871-bd2d-d4239f21754e/detail",
        "description": "Telah terjadi erupsi G. Anak Krakatau,Lampung pada hari Sabtu, 11 Juli 2026, pukul 23:34 WIB. Visual letusan tidak teramati. Letusan ini terekam di seismogram dengan amplitudo maksimum 45.0 mm dan durasi sementara +/- 20.0 detik.",
        "photo": "https://magma.vsi.esdm.go.id/img/crs/VEN_KRA20260711233854.png"
      }
    },
    {
      "id": "af481a82-c8b9-4c33-801f-e376c92c1485",
      "code_ga": "KRA",
      "nama_gunung_api": "Anak Krakatau",
      "latitude": -6.102,
      "longitude": 105.423,
      "elevation": 157.0,
      "local_date": "2026-07-11",
      "local_time": "17:10",
      "local_datetime": "2026-07-11 17:10:00",
      "time_zone": "WIB",
      "iso_datetime": "2026-07-11T10:10:00Z",
      "foto": "https://magma.vsi.esdm.go.id/img/crs/VEN_KRA20260711171334.png",
      "tingkat_aktivitas": "Level III (Siaga)",
      "rekomendasi": "Masyarakat/pengunjung/wisatawan/pendaki tidak mendekati G. Anak Krakatau atau beraktivitas dalam radius 3 km dari kawah aktif.",
      "deskripsi": {
        "visual": "Telah terjadi erupsi G. Anak Krakatau,Lampung pada hari Sabtu, 11 Juli 2026, pukul 17:10 WIB dengan tinggi kolom abu teramati ± 200 m di atas puncak (± 357.0 m di atas permukaan laut). Kolom abu teramati berwarna kelabu dengan intensitas tebal ke arah barat laut. \n\nLetusan ini terekam di seismogram ... [70 chars trimmed]",
        "instrumental": "Erupsi ini terekam di seismograf dengan amplitudo maksimum 49.0 mm dan durasi 65.0 detik."
      },
      "pelapor": "Rioboniek Situmorang",
      "share": {
        "url": "https://magma.esdm.go.id/volcano/eruption-notice/af481a82-c8b9-4c33-801f-e376c92c1485/detail",
        "description": "Telah terjadi erupsi G. Anak Krakatau,Lampung pada hari Sabtu, 11 Juli 2026, pukul 17:10 WIB dengan tinggi kolom abu teramati ± 200 m di atas puncak (± 357.0 m di atas permukaan laut). Kolom abu teramati berwarna kelabu dengan intensitas tebal ke arah barat laut. \n\nLetusan ini terekam di seismogram ... [70 chars trimmed]",
        "photo": "https://magma.vsi.esdm.go.id/img/crs/VEN_KRA20260711171334.png"
      }
    },
    "... 13 more item(s) trimmed"
  ],
  "links": {
    "first": "https://vsi.esdm.go.id/data/api/v2/volcano/ven/filter?page=1",
    "last": "https://vsi.esdm.go.id/data/api/v2/volcano/ven/filter?page=2",
    "prev": null,
    "next": "https://vsi.esdm.go.id/data/api/v2/volcano/ven/filter?page=2"
  },
  "meta": {
    "from": 1,
    "path": "https://vsi.esdm.go.id/data/api/v2/volcano/ven/filter",
    "to": 15,
    "total": 19,
    "current_page": 1,
    "last_page": 2,
    "per_page": 15
  }
}
```

#### VONA (Volcano Observatory Notice for Aviation)

Contains: **Daftar VONA**, **VONA by ID**, **VONA Terkini**, **Cari VONA**

Aviation-safety notices issued when a volcano erupts: eruption time, plume height, ash color, and ash dispersal direction. VONAs are sent routinely to agencies responsible for national and international aviation safety. Endpoints cover the notice list, a single notice by id, the latest notice across all volcanoes, and a date-range search. See also the **Common Alerting Protocol (CAP)** folder for the XML/CAP-formatted equivalents used by aviation warning systems.

##### Daftar VONA

```
GET {{url}}/api/v2/volcano/vona
```

This endpoint is used to get the list of VONAs (Volcano Observatory Notice for Aviation) issued by volcano observation posts across Indonesia, newest first.

Legacy path : /api/v1/vona

###### Parameters

| Key | Overview | Value |
|---|---|---|
| page | Page number, starting at 1. Each page contains up to 15 VONAs. | `int`, optional, default `1` |

###### Response

Response has 3 main keys: `data` (the VONAs, fields below), `links` and `meta`.

| Key | Overview | Value |
|---|---|---|
| links | 4 keys: 1. `first` — first page of data. 2. `last` — last page of data. 3. `prev` — previous page (`null` on the first page). 4. `next` — next page (`null` on the last page). | `object` |
| meta | Additional endpoint info: 1. `current_page` — current page 2. `from` — index of the first item on the current page. 3. `last_page` — last page number 4. `path` — API link for the current page. 5. `per_page` — items per page. 6. `to` — index of the last item on the current page 7. `total` — total item count. | `object` |

Fields inside `data`:

| Key | Overview | Value |
|---|---|---|
| uuid | VONA ID; use it with **VONA by ID** | `string(uuid)` |
| noticenumber | VONA notice number; use it with CAP **VONA by Notice Number** | `string` |
| issued / issued_utc | Issued time, local (`Y-m-d H:i:s`) / UTC (ISO 8601) | `string` |
| code_id | Volcano code | `string` |
| smithsonian_id | Volcano ID on the Smithsonian Global Volcanism Program | `int` |
| volcano | Volcano name | `string` |
| cu_code | Current aviation color code | `string` |
| prev_code | Previous aviation color code | `string` |
| location | Volcano coordinates (DMS format) | `string` |
| vas | Volcanic Activity Summary | `string` |
| vch_summit | Ash column height above summit | `float` |
| vch_asl | Ash column height above sea level (masl) | `int` |
| vch_other | Ash column height, other notes | `string` |
| remarks | Additional notes | `string\|null` |
| type | VONA type, e.g. `REAL` | `string` |
| sent | Whether the VONA has been sent to aviation | `boolean` |
| volcano_information.code / .name | Volcano code and name | `string` |
| volcano_information.latitude / .longitude / .elevation | Volcano location & elevation | `float` |
| description | Human-readable summary of the VONA (activity summary plus ash-cloud note) | `string` |
| share.url | URL to the MAGMA Indonesia page for this VONA, for social sharing | `string` |
| share.description | VONA summary, for social sharing | `string` |

**Example: Response - Daftar VONA** (200 OK)

```json
{
  "data": [
    {
      "uuid": "0f1ce343-6e7d-4901-a279-15d81659b6ea",
      "noticenumber": "2026SMR2282",
      "issued": "2026-12-05 12:39:00",
      "issued_utc": "2026-12-05T05:39:00Z",
      "code_id": "SMR",
      "smithsonian_id": 263300,
      "volcano": "Semeru",
      "cu_code": "ORANGE",
      "prev_code": "ORANGE",
      "location": "S 08 deg 06 min 29 sec E 112 deg 55 min 12 sec",
      "vas": "Eruption at 0539 UTC (1239 local).",
      "vch_summit": 0.0,
      "vch_asl": 0,
      "vch_other": "",
      "remarks": null,
      "type": "REAL",
      "sent": true,
      "volcano_information": {
        "code": "SMR",
        "name": "Semeru",
        "latitude": -8.108,
        "longitude": 112.92,
        "elevation": 3676.0
      },
      "description": "Eruption at 0539 UTC (1239 local). Ash-cloud is not observed. ",
      "share": {
        "url": "https://magma.esdm.go.id/volcano/vona/issued/0f1ce343-6e7d-4901-a279-15d81659b6ea/detail",
        "description": "Eruption at 0539 UTC (1239 local). Ash-cloud is not observed. "
      }
    },
    {
      "uuid": "97d24cce-0f0e-40b7-9cca-1da35dae16f4",
      "noticenumber": "2026SMR2281",
      "issued": "2026-12-05 12:39:00",
      "issued_utc": "2026-12-05T05:39:00Z",
      "code_id": "SMR",
      "smithsonian_id": 263300,
      "volcano": "Semeru",
      "cu_code": "ORANGE",
      "prev_code": "ORANGE",
      "location": "S 08 deg 06 min 29 sec E 112 deg 55 min 12 sec",
      "vas": "Eruption at 0539 UTC (1239 local).",
      "vch_summit": 0.0,
      "vch_asl": 0,
      "vch_other": "",
      "remarks": null,
      "type": "REAL",
      "sent": false,
      "volcano_information": {
        "code": "SMR",
        "name": "Semeru",
        "latitude": -8.108,
        "longitude": 112.92,
        "elevation": 3676.0
      },
      "description": "Eruption at 0539 UTC (1239 local). Ash-cloud is not observed. ",
      "share": {
        "url": "https://magma.esdm.go.id/volcano/vona/issued/97d24cce-0f0e-40b7-9cca-1da35dae16f4/detail",
        "description": "Eruption at 0539 UTC (1239 local). Ash-cloud is not observed. "
      }
    },
    "... 13 more item(s) trimmed"
  ],
  "links": {
    "first": "https://vsi.esdm.go.id/data/api/v2/volcano/vona?page=1",
    "last": "https://vsi.esdm.go.id/data/api/v2/volcano/vona?page=1108",
    "prev": null,
    "next": "https://vsi.esdm.go.id/data/api/v2/volcano/vona?page=2"
  },
  "meta": {
    "from": 1,
    "path": "https://vsi.esdm.go.id/data/api/v2/volcano/vona",
    "to": 15,
    "total": 16615,
    "current_page": 1,
    "last_page": 1108,
    "per_page": 15
  }
}
```

##### VONA by ID

```
GET {{url}}/api/v2/volcano/vona/:uuid
```

This endpoint is used to get the detail of a single VONA by ID.

Legacy path : /api/v1/vona/{uuid}

###### URL variable

| Key | Overview | Value |
|---|---|---|
| id | VONA ID (UUID, field `uuid` on Daftar VONA) | `string(uuid)` |

Response has the same shape as one item in **Daftar VONA**.

###### Errors

404 if id is not found.

**Example: Response - VONA by ID** (200 OK)

```json
{
  "success": true,
  "data": {
    "uuid": "1d608c43-73cd-4bc8-9652-5c898176da26",
    "noticenumber": "2026SMR1415",
    "issued": "2026-07-14 19:48:00",
    "issued_utc": "2026-07-14T12:48:00Z",
    "code_id": "SMR",
    "smithsonian_id": 263300,
    "volcano": "Semeru",
    "cu_code": "ORANGE",
    "prev_code": "ORANGE",
    "location": "S 08 deg 06 min 29 sec E 112 deg 55 min 12 sec",
    "vas": "Eruption with volcanic ash cloud at 1248 UTC (1948 local).",
    "vch_summit": 2776.0,
    "vch_asl": 900,
    "vch_other": "Ash cloud moving to east.",
    "remarks": null,
    "type": "REAL",
    "sent": true,
    "volcano_information": {
      "code": "SMR",
      "name": "Semeru",
      "latitude": -8.108,
      "longitude": 112.92,
      "elevation": 3676.0
    },
    "description": "Eruption with volcanic ash cloud at 1248 UTC (1948 local). Best estimate of ash-cloud top is around 14643 FT (4576 M) above sea level or 2880 FT (900 M) above summit. May be higher than what can be observed clearly. Source of height data: ground observer. Ash cloud moving to east.",
    "share": {
      "url": "https://magma.esdm.go.id/volcano/vona/issued/1d608c43-73cd-4bc8-9652-5c898176da26/detail",
      "description": "Eruption with volcanic ash cloud at 1248 UTC (1948 local). Best estimate of ash-cloud top is around 14643 FT (4576 M) above sea level or 2880 FT (900 M) above summit. May be higher than what can be observed clearly. Source of height data: ground observer. Ash cloud moving to east."
    }
  }
}
```

##### VONA Terkini

```
GET {{url}}/api/v2/volcano/vona/latest
```

Shows the latest VONA across all volcanoes in Indonesia.

Legacy path : /api/v1/vona/latest

Response has the same shape as one item in **Daftar VONA**.

**Example: Response - VONA Terkini** (200 OK)

```json
{
  "success": true,
  "data": {
    "uuid": "0f1ce343-6e7d-4901-a279-15d81659b6ea",
    "noticenumber": "2026SMR2282",
    "issued": "2026-12-05 12:39:00",
    "issued_utc": "2026-12-05T05:39:00Z",
    "code_id": "SMR",
    "smithsonian_id": 263300,
    "volcano": "Semeru",
    "cu_code": "ORANGE",
    "prev_code": "ORANGE",
    "location": "S 08 deg 06 min 29 sec E 112 deg 55 min 12 sec",
    "vas": "Eruption at 0539 UTC (1239 local).",
    "vch_summit": 0.0,
    "vch_asl": 0,
    "vch_other": "",
    "remarks": null,
    "type": "REAL",
    "sent": true,
    "volcano_information": {
      "code": "SMR",
      "name": "Semeru",
      "latitude": -8.108,
      "longitude": 112.92,
      "elevation": 3676.0
    },
    "description": "Eruption at 0539 UTC (1239 local). Ash-cloud is not observed. ",
    "share": {
      "url": "https://magma.esdm.go.id/volcano/vona/issued/0f1ce343-6e7d-4901-a279-15d81659b6ea/detail",
      "description": "Eruption at 0539 UTC (1239 local). Ash-cloud is not observed. "
    }
  }
}
```

##### Cari VONA

```
GET {{url}}/api/v2/volcano/vona/filter?code=KRA&start_date=2026-07-01&end_date=2026-07-13
```

This endpoint is used to search a volcano's VONAs within a date range.

Legacy path : /api/v1/vona/filter

###### Parameters

| Key | Overview | Value |
|---|---|---|
| code | Volcano code | `string`, required |
| start_date | Search start date | `date:YYYY-MM-DD`, optional — minimum `2015-05-01`, cannot be after today |
| end_date | Search end date | `date:YYYY-MM-DD`, optional — must be ≥ start_date, cannot be after today |
| page | Page number | `int`, optional, default `1` |

Response has the same shape as **Daftar VONA**, wrapped in pagination.

**Example: Response - Cari VONA** (200 OK)

```json
{
  "data": [
    {
      "uuid": "c00f56ad-a699-48ad-b631-85aa2532ca1e",
      "noticenumber": "2026KRA018",
      "issued": "2026-07-09 16:46:00",
      "issued_utc": "2026-07-09T09:46:00Z",
      "code_id": "KRA",
      "smithsonian_id": 262000,
      "volcano": "Anak Krakatau",
      "cu_code": "ORANGE",
      "prev_code": "ORANGE",
      "location": "S 06 deg 06 min 07 sec E 105 deg 25 min 23 sec",
      "vas": "Eruption with volcanic ash cloud at 0946 UTC (1646 local).",
      "vch_summit": -243.0,
      "vch_asl": 400,
      "vch_other": "Ash cloud moving from north to northwest.",
      "remarks": "Eruption recorded on seismogram with maximum amplitude 53 mm and maximum duration 34 second. Tremor recorded on seismogram with maximum amplitude 20 mm. Current visual observations of Mount Anak Krakatau show clear, with light winds blowing toward the northwest to north. The volcano is clearly visib... [117 chars trimmed]",
      "type": "REAL",
      "sent": true,
      "volcano_information": {
        "code": "KRA",
        "name": "Anak Krakatau",
        "latitude": -6.102,
        "longitude": 105.423,
        "elevation": 157.0
      },
      "description": "Eruption with volcanic ash cloud at 0946 UTC (1646 local). Best estimate of ash-cloud top is around 1782 FT (557 M) above sea level or 1280 FT (400 M) above summit. May be higher than what can be observed clearly. Source of height data: ground observer. Ash cloud moving from north to northwest.",
      "share": {
        "url": "https://magma.esdm.go.id/volcano/vona/issued/c00f56ad-a699-48ad-b631-85aa2532ca1e/detail",
        "description": "Eruption with volcanic ash cloud at 0946 UTC (1646 local). Best estimate of ash-cloud top is around 1782 FT (557 M) above sea level or 1280 FT (400 M) above summit. May be higher than what can be observed clearly. Source of height data: ground observer. Ash cloud moving from north to northwest."
      }
    },
    {
      "uuid": "a0fe5578-9af0-428c-9b2f-69a716482741",
      "noticenumber": "2026KRA017",
      "issued": "2026-07-08 05:50:00",
      "issued_utc": "2026-07-07T22:50:00Z",
      "code_id": "KRA",
      "smithsonian_id": 262000,
      "volcano": "Anak Krakatau",
      "cu_code": "ORANGE",
      "prev_code": "ORANGE",
      "location": "S 06 deg 06 min 07 sec E 105 deg 25 min 23 sec",
      "vas": "Eruption with volcanic ash cloud at 2250 UTC (0550 local).",
      "vch_summit": -93.0,
      "vch_asl": 250,
      "vch_other": "Ash cloud moving from north to northwest.",
      "remarks": null,
      "type": "REAL",
      "sent": false,
      "volcano_information": {
        "code": "KRA",
        "name": "Anak Krakatau",
        "latitude": -6.102,
        "longitude": 105.423,
        "elevation": 157.0
      },
      "description": "Eruption with volcanic ash cloud at 2250 UTC (0550 local). Best estimate of ash-cloud top is around 1302 FT (407 M) above sea level or 800 FT (250 M) above summit. May be higher than what can be observed clearly. Source of height data: ground observer. Ash cloud moving from north to northwest.",
      "share": {
        "url": "https://magma.esdm.go.id/volcano/vona/issued/a0fe5578-9af0-428c-9b2f-69a716482741/detail",
        "description": "Eruption with volcanic ash cloud at 2250 UTC (0550 local). Best estimate of ash-cloud top is around 1302 FT (407 M) above sea level or 800 FT (250 M) above summit. May be higher than what can be observed clearly. Source of height data: ground observer. Ash cloud moving from north to northwest."
      }
    },
    "... 5 more item(s) trimmed"
  ],
  "links": {
    "first": "https://vsi.esdm.go.id/data/api/v2/volcano/vona/filter?page=1",
    "last": "https://vsi.esdm.go.id/data/api/v2/volcano/vona/filter?page=1",
    "prev": null,
    "next": null
  },
  "meta": {
    "from": 1,
    "path": "https://vsi.esdm.go.id/data/api/v2/volcano/vona/filter",
    "to": 7,
    "total": 7,
    "current_page": 1,
    "last_page": 1,
    "per_page": 15
  }
}
```

#### Visual

Contains: **Visual Monitoring**, **Visual by ID**

Live imagery from CCTV/IRCAM/Thermal cameras installed at monitored volcanoes, grouped by volcano. Images come straight from the outpost live stream — each call returns whatever frame was latest at that moment, and a given returned frame URL is immutable (always the same image). `Visual by ID` looks up a single camera by its natural key `{volcano_code}:{station}:{sensor}`.

##### Visual Monitoring

```
GET {{url}}/api/v2/volcano/visual
```

This endpoint is used to get the list of active, published CCTV/IRCAM/Thermal cameras, grouped by volcano. Images come straight from outpost-hub live stream; each request returns whatever frame is latest at that moment.

Legacy path : /api/v1/home/gunung-api/cctv

###### Parameters

| Key | Overview | Value |
|---|---|---|
| volcano_code | Filter by volcano code | `string`, optional |
| page | Page number, **starting at 0** (not 1) | `int`, optional, default `0` |
| size | Items per page | `int`, optional, default `10` |
| search | Case-insensitive partial match on volcano name or station | `string`, optional |

Example: `{{url}}/api/v2/volcano/visual?volcano_code=KRA&page=0&size=20`

###### Response

Inside `data`:

| Key | Overview | Value |
|---|---|---|
| total | Total number of cameras matching the filter | `int` |
| offset | Index of the first item on this page (`page × size`) | `int` |
| limit | Items per page (the `size` sent) | `int` |
| data | The cameras, fields below | `array` |

Fields inside `data.data`:

| Key | Overview | Value |
|---|---|---|
| id | Camera natural key `{volcano_code}:{station}:{sensor}:{index}`, e.g. `KRA:LV93:CCTV:0`, used on **Visual by ID** | `string` |
| volcano_code / volcano_name | Volcano the camera belongs to | `string` |
| station | Observation station name | `string` |
| sensor | Sensor type | `enum:CCTV,IRCAM,THERMAL` |
| hit | View count for this camera | `int` |
| captured_at | Timestamp of the latest frame, UTC ISO 8601 (can be null, and can look stale — that means the camera is having issues, not a bug) | `datetime\|null` |
| urls | Image URLs (static, immutable per frame) | `array` of `string` |

**Note:** frames are immutable — a given URL always returns the same image forever. Call this endpoint again for the latest frame.

**Example: Response - Visual Monitoring** (200 OK)

```json
{
  "success": true,
  "data": {
    "total": 78,
    "offset": 0,
    "limit": 10,
    "data": [
      {
        "id": "AMB:PAMB:CCTV:0",
        "volcano_code": "AMB",
        "volcano_name": "Ambang",
        "station": "PAMB",
        "sensor": "CCTV",
        "hit": 6,
        "captured_at": "2026-08-03T07:16:10Z",
        "urls": [
          "https://vsi.esdm.go.id/outpost-hub/visual-images/render/2026-08-03_15-16-10_224.jpg"
        ]
      },
      {
        "id": "KRA:LV93:CCTV:0",
        "volcano_code": "KRA",
        "volcano_name": "Anak Krakatau",
        "station": "LV93",
        "sensor": "CCTV",
        "hit": 4,
        "captured_at": "2026-08-03T07:24:24Z",
        "urls": [
          "https://vsi.esdm.go.id/outpost-hub/visual-images/render/2026-08-03_14-24-24_191.jpg"
        ]
      },
      "... 8 more item(s) trimmed"
    ]
  }
}
```

##### Visual by ID

```
GET {{url}}/api/v2/volcano/visual/:id/detail
```

This endpoint is used to get the detail of a single CCTV/IRCAM/Thermal camera by id (natural key), taken from the `id` field on Visual Monitoring.

id can be gathered from /api/v2/volcano/visual response

###### URL variable

| Key | Overview | Value |
|---|---|---|
| id | Camera natural key, format `{volcano_code}:{station}:{sensor}:{index}`, e.g. `KRA:LV93:CCTV:0` (`index` = camera number at that station, from 0). Any other shape returns 404 | `string` |

Response has the same shape as one item in **Visual Monitoring**.

###### Errors

404 if id is not found / camera is not published.

**Example: Response - Visual by ID** (200 OK)

```json
{
  "success": true,
  "data": {
    "id": "KRA:LV93:CCTV:0",
    "volcano_code": "KRA",
    "volcano_name": "Anak Krakatau",
    "station": "LV93",
    "sensor": "CCTV",
    "hit": 512,
    "captured_at": "2026-11-04T10:32:16Z",
    "urls": [
      "https://vsi.esdm.go.id/outpost-hub/visual-images/render/2026-11-04_17-32-16_928.jpg"
    ]
  }
}
```

#### Seismik

Contains: **Helicorder**, **Render**

Seismograph (helicorder) drum images for monitored volcanoes. `Helicorder` lists active, published seismometers with a preview image; `Render` returns the full-size, on-demand helicorder image for a single seismometer by its SCNL code (`Station_Channel_Network_Location`). Unlike Visual's immutable frames, helicorder images refresh continuously — don't cache the render URL client-side for more than a few minutes.

##### Helicorder

```
GET {{url}}/api/v2/volcano/helicorder
```

This endpoint is used to get the list of active, published seismometers, with a preview of their helicorder recording.

Legacy path : /api/winston/helicorder

###### Parameters

| Key | Overview | Value |
|---|---|---|
| volcano_code | Filter by volcano code | `string`, optional |
| page | Page number, **starting at 0** (not 1) | `int`, optional, default `0` |
| size | Items per page | `int`, optional, default `10` |
| search | Case-insensitive partial match on volcano name | `string`, optional |

Example: `{{url}}/api/v2/volcano/helicorder?volcano_code=SMR&page=0&size=20`

###### Response

Inside `data`:

| Key | Overview | Value |
|---|---|---|
| total | Total number of seismometers matching the filter | `int` |
| offset | Index of the first item on this page (`page × size`) | `int` |
| limit | Items per page (the `size` sent) | `int` |
| data | The seismometers, fields below | `array` |

Fields inside `data.data`:

| Key | Overview | Value |
|---|---|---|
| id | Internal seismometer ID (opaque, don't parse it) | `int` |
| volcano_code / volcano_name | Volcano the seismometer belongs to | `string` |
| scnl | SCNL code (Station_Channel_Network_Location) — used on **Render** | `string` |
| station / channel / network / location | SCNL components, split from the `scnl` field | `string` |
| hit | View count | `int` |
| preview.url | Helicorder preview image URL (thumbnail size). When the station has no recent data the image is a "No helicorder data" placeholder (still `200 image/png`) | `string` |
| preview.original_file_name | File name of the image, `{scnl}.png` | `string` |
| preview.token | Legacy field, always `null` | `null` |
| preview.caption | Legacy field, always `null` | `null` |

**Example: Response - Helicorder** (200 OK)

```json
{
  "success": true,
  "data": {
    "total": 158,
    "offset": 0,
    "limit": 10,
    "data": [
      {
        "id": 1155,
        "volcano_code": "AGU",
        "volcano_name": "Agung",
        "scnl": "GTOH_EHZ_VG_00",
        "station": "GTOH",
        "channel": "EHZ",
        "network": "VG",
        "location": "00",
        "hit": 5,
        "preview": {
          "token": null,
          "original_file_name": "GTOH_EHZ_VG_00.png",
          "url": "https://vsi.esdm.go.id/data/api/public/data-feed/1155/image?size=thumb",
          "caption": null
        }
      },
      {
        "id": 1360,
        "volcano_code": "AGU",
        "volcano_name": "Agung",
        "scnl": "PSAG_EHZ_VG_00",
        "station": "PSAG",
        "channel": "EHZ",
        "network": "VG",
        "location": "00",
        "hit": 14,
        "preview": {
          "token": null,
          "original_file_name": "PSAG_EHZ_VG_00.png",
          "url": "https://vsi.esdm.go.id/data/api/public/data-feed/1360/image?size=thumb",
          "caption": null
        }
      },
      "... 8 more item(s) trimmed"
    ]
  }
}
```

##### Render

```
GET {{url}}/api/v2/volcano/helicorder/:scnl/detail
```

This endpoint is used to get the detail of a single seismometer, including the full-size helicorder image, by SCNL code.

Legacy path : /api/winston/helicorder/{scnl}

###### URL variable

| Key | Overview | Value |
|---|---|---|
| scnl | Seismometer SCNL code (`scnl` field on Helicorder), e.g. `PSAG_EHZ_VG_00` | `string` |

Response has the same shape as one item in **Helicorder**; `preview.url` on this endpoint points to the full-size helicorder image (not the thumbnail).

The helicorder image is rendered on-demand (not a static file) and refreshes every few minutes — don't cache this URL client-side for longer than a few minutes.

###### Errors

404 if scnl is not found / seismometer is not published.

**Example: Response - Render** (200 OK)

```json
{
  "success": true,
  "data": {
    "id": 1155,
    "volcano_code": "AGU",
    "volcano_name": "Agung",
    "scnl": "GTOH_EHZ_VG_00",
    "station": "GTOH",
    "channel": "EHZ",
    "network": "VG",
    "location": "00",
    "hit": 6,
    "preview": {
      "token": null,
      "original_file_name": "GTOH_EHZ_VG_00.png",
      "url": "https://vsi.esdm.go.id/data/api/public/data-feed/1155/image?size=full",
      "caption": null
    }
  }
}
```

### Gerakan Tanah

Contains: **Daftar Tanggapan Gerakan Tanah**, **Gerakan Tanah by ID**, **Tanggapan Kejadian Terkini**, **Cari Tanggapan Kejadian**

Ground-movement (landslide) events and PVMBG's field response to them: event location and time, impact (casualties, damaged/threatened houses, buildings, land, roads), vulnerability level, and — once a field team has completed its study — a technical recommendation. Endpoints cover the response list, a single response by id, the latest response, and a date-range search.

#### Daftar Tanggapan Gerakan Tanah

```
GET {{url}}/api/v2/ground-movement
```

Gives the list of ground-movement events and the responses made for them. Sorted by most recent report.

---

###### Request Parameters

Example: `https://vsi.esdm.go.id/data/api/v2/ground-movement?page=10`

| Key | Overview | Value |
|---|---|---|
| page | Page number, starting at 1. Each page contains up to 15 reports. | `int`, optional, default `1` |

---

###### Responses

Notes on the response:

1. Response has 3 main keys: `data`, `links`, and `meta`.
2. Each main key has its own subkeys.
3. `deskripsi`, `kerentanan` and `rekomendasi` are **plain-text excerpts**: HTML removed, cut at 300 characters with `…` appended when longer. The full text is on **Gerakan Tanah by ID** (use `id`).

| Key | Overview | Value |
|---|---|---|
| data | All data related to the ground-movement events | `array` |
| links | 4 keys: 1. `first` — first page of data. 2. `last` — last page of data. 3. `prev` — previous page (`null` on the first page). 4. `next` — next page (`null` on the last page). | `object` |
| meta | Additional endpoint info: 1. `current_page` — current page 2. `from` — index of the first item on the current page. 3. `last_page` — last page number 4. `path` — API link for the current page. 5. `per_page` — items per page. 6. `to` — index of the last item on the current page 7. `total` — total item count. | `object` |

---

Fields inside `data`:

| Key | Overview | Value |
|---|---|---|
| id | Report ID (UUID); use it with **Gerakan Tanah by ID** | `string(uuid)` |
| judul | Ground-movement report title | `string` |
| pelapor | Report author name | `string` |
| local_datetime | Local time of the event | `datetime:Y-m-d H:i:s` |
| updated_at | Local time the report was last updated | `datetime:Y-m-d H:i:s` |
| time_zone | Indonesian time zone | `enum:WIB,WITA,WIT` |
| iso_datetime | Event time, ISO 8601 format | `datetime:Y-m-d\TH:i:sO` |
| latitude | Event latitude | `float` |
| longitude | Event longitude | `float` |
| provinsi | Province name | `string` |
| kabupaten_kota | Regency/city name | `string` |
| kecamatan | District name | `string` |
| kelurahan | Village/sub-district name | `string` |
| deskripsi | Short event description (plain-text excerpt, max 300 characters + `…`) | `string` |
| kerentanan | Area condition / vulnerability (plain-text excerpt, max 300 characters + `…`); `null` when not filled in | `string\|null` |
| rekomendasi | Recommendation (plain-text excerpt, max 300 characters + `…`). `null` means the response is still under field-team evaluation | `string\|null` |
| url | URL to the related report detail | `string` |
| thumbnail | Report thumbnail image URL; `null` when the report has none | `string` / `null` |
| share.url | URL to the MAGMA Indonesia page for this event, for social sharing | `string` |
| share.description | Event description, for social sharing | `string` |

**Example: Contoh Response - Daftar Tanggapan Gerakan Tanah** (200 OK)

```json
{
  "data": [
    {
      "id": "65e862d6-9f63-4bca-9e76-f2088a01c3dc",
      "judul": "Laporan Pemeriksaan Lahan Relokasi  di Kecamatan Batahan, Kabupaten Mandailing Natal,  Provinsi Sumatera Utara",
      "pelapor": "Iskandar, S.T.",
      "local_datetime": "2026-11-25 12:21:00",
      "updated_at": "2026-11-25 13:27:02",
      "time_zone": "WIB",
      "iso_datetime": "2026-11-25T12:21:00+07:00",
      "latitude": 0.347016,
      "longitude": 99.196242,
      "provinsi": "SUMATERA UTARA",
      "kabupaten_kota": "KABUPATEN MANDAILING NATAL",
      "kecamatan": "BATAHAN",
      "kelurahan": "BATAHAN III",
      "deskripsi": "Bersama ini kami sampaikan laporan hasil penyelidikan calon lahan relokasi/huntap di Kecamatan Batahan, Kabupaten Mandailing Natal, Provinsi Sumatera Utara berdasarkan surat dari Dinas Perumahan Rakyat dan Kawasan Permukiman Serta Pertanahan Kabupaten Mandailing Natal nomor…",
      "kerentanan": "Kondisi Daerah Calon Relokasi: Morfologi Wilayah calon relokasi/hunian tetap di Desa Batahan III, Kecamatan Batahan, Kabupaten Mandailing Natal secara umum merupakan bagian dari bentang alam dataran rendah. Berdasarkan hasil pengamatan lapangan dan interpretasi foto udara, morfologi daerah calon…",
      "rekomendasi": "Kesimpulan dan Rekomendasi Kesimpulan Berdasarkan hasil penelaahan terhadap kondisi morfologi, geologi, hidrologi, tata guna lahan, dan zona kerentanan gerakan tanah pada calon lahan relokasi/hunian tetap di Desa Batahan III, Kecamatan Batahan, Kabupaten Mandailing Natal, dapat disampaikan…",
      "url": "https://vsi.esdm.go.id/data/api/v2/ground-movement/65e862d6-9f63-4bca-9e76-f2088a01c3dc",
      "thumbnail": "https://vsi.esdm.go.id/data/api/files/d552f00f-a125-454d-a9b2-29071971d82d",
      "share": {
        "url": "https://magma.esdm.go.id/landslide/investigation/65e862d6-9f63-4bca-9e76-f2088a01c3dc/detail",
        "description": "Bersama ini kami sampaikan laporan hasil penyelidikan calon lahan relokasi/huntap di Kecamatan Batahan, Kabupaten Mandailing Natal, Provinsi Sumatera Utara berdasarkan surat dari Dinas Perumahan Rakyat dan Kawasan Permukiman Serta Pertanahan Kabupaten Mandailing Natal nomor…"
      }
    },
    {
      "id": "f193f627-0c47-425f-b862-862fbcc3db07",
      "judul": "Laporan Penyelidikan Kajian Rencana Lahan Relokasi di Kecamatan Singajaya, Kabupaten Garut, Provinsi Jawa Barat ",
      "pelapor": "Kibar Muhammad Suryadana, S.T.",
      "local_datetime": "2026-11-03 07:35:00",
      "updated_at": "2026-11-03 10:13:04",
      "time_zone": "WIB",
      "iso_datetime": "2026-11-03T07:35:00+07:00",
      "latitude": -7.467332,
      "longitude": 107.886408,
      "provinsi": "JAWA BARAT",
      "kabupaten_kota": "KABUPATEN GARUT",
      "kecamatan": "SINGAJAYA",
      "kelurahan": "GIRIMUKTI",
      "deskripsi": "Bersama ini kami sampaikan laporan hasil penyelidikan lapangan terkait rencana lahan relokasi di Kecamatan Singajaya, Kabupaten Garut, Provinsi Jawa Barat berdasarkan surat permohonan dari Badan Penanggulangan Bencana Daerah Kabupaten Garut dengan Nomor: 300.2.1/3678/BPBD pada tanggal 28 September…",
      "kerentanan": null,
      "rekomendasi": "Kesimpulan dan Rekomendasi Teknis Kesimpulan Lokasi A Kampung Ciudian, Desa Giri Mukti Berdasarkan Peta Zona Kerentanan Gerakan Tanah Kabupaten Garut, calon lahan di Kp. Ciudian, Desa Girimukti ini terletak pada Zona Kerentanan Gerakan Tanah Menengah hingga Tinggi; Secara teknis, lahan tersebut…",
      "url": "https://vsi.esdm.go.id/data/api/v2/ground-movement/f193f627-0c47-425f-b862-862fbcc3db07",
      "thumbnail": "https://vsi.esdm.go.id/data/api/files/48bb5579-ea24-418c-845e-f7233d21ef89",
      "share": {
        "url": "https://magma.esdm.go.id/landslide/investigation/f193f627-0c47-425f-b862-862fbcc3db07/detail",
        "description": "Bersama ini kami sampaikan laporan hasil penyelidikan lapangan terkait rencana lahan relokasi di Kecamatan Singajaya, Kabupaten Garut, Provinsi Jawa Barat berdasarkan surat permohonan dari Badan Penanggulangan Bencana Daerah Kabupaten Garut dengan Nomor: 300.2.1/3678/BPBD pada tanggal 28 September…"
      }
    },
    "... 1 more item(s) trimmed"
  ],
  "links": {
    "first": "https://vsi.esdm.go.id/data/api/v2/ground-movement?page=1",
    "last": "https://vsi.esdm.go.id/data/api/v2/ground-movement?page=15",
    "prev": null,
    "next": "https://vsi.esdm.go.id/data/api/v2/ground-movement?page=2"
  },
  "meta": {
    "from": 1,
    "path": "https://vsi.esdm.go.id/data/api/v2/ground-movement",
    "to": 15,
    "total": 214,
    "current_page": 1,
    "last_page": 15,
    "per_page": 15
  }
}
```

#### Gerakan Tanah by ID

```
GET {{url}}/api/v2/ground-movement/65e862d6-9f63-4bca-9e76-f2088a01c3dc
```

This endpoint is used to view a ground-movement event report's detail by report ID.

---

###### URL variable

Example: `https://vsi.esdm.go.id/data/api/v2/ground-movement/{id}`

`id` is the report ID (field `id` on **Daftar Tanggapan Gerakan Tanah**), so the URL becomes:
`https://vsi.esdm.go.id/data/api/v2/ground-movement/65e862d6-9f63-4bca-9e76-f2088a01c3dc`

Replace the ID at the end of this request's URL to look up another report. Every call increments the report's view count.

| Key | Overview | Value |
|---|---|---|
| id | Ground-movement report ID | `string(uuid)` |

Errors: `404` if `id` is not found or not published.

---

##### Responses

Fields inside `data`:

1. `laporan` — general information about the ground-movement report.
2. `rekomendasi` — given once a study and analysis of the event has been completed.
3. `share` — for social media sharing.

| Key | Overview | Value |
|---|---|---|
| laporan.id | Ground-movement report ID | `string(uuid)` |
| laporan.peta | URL to the Landslide Vulnerability Zone (ZKGT) map — **not yet implemented, currently always `null`** | `string\|null` |
| laporan.pelapor | Name of the person who filed the response | `string` |
| laporan.judul | Ground-movement response title | `string` |
| laporan.local_date | Event date in WIB, e.g. `2026-11-25` | `date:Y-m-d` |
| laporan.local_time | Event time in WIB, **dash-separated**, e.g. `12-21-00` | `string:H-i-s` |
| laporan.local_datetime | Event date and time in WIB, e.g. `2026-11-25 12:21:00` | `datetime:Y-m-d H:i:s` |
| laporan.time_zone | Time zone of the local fields; always `WIB` | `string` |
| laporan.iso_datetime | Event time, ISO 8601 with offset, e.g. `2026-11-25T12:21:00+07:00` | `datetime:Y-m-d\TH:i:sP` |
| laporan.updated_at | Response update time, narrative form (Indonesian), e.g. `Diperbarui pada tanggal 25 November 2026, pukul 13:27:02 WIB` | `string` |
| laporan.tingkat_kerentanan | Ground-movement vulnerability level — **not yet implemented, currently always an empty array `[]`** | `array` |
| laporan.deskripsi | Full report text (HTML), the same text shown on magma.esdm.go.id. Event responses: introduction, place and time, event type, impact, area condition and causative factor sections. Investigation reports: introduction, place and time and area condition | `string` |
| laporan.foto_sosialisasi | Community outreach photo URL (single photo, not a collection) | `string\|null` |
| laporan.foto_kejadian | Event photo URLs (collection) | `array\|null` |
| rekomendasi | Ground-movement event recommendation, as HTML fragments (one per line of the original text; join them in order to render) | `array\|null` |
| share.url | URL to the MAGMA Indonesia page for this event, for social sharing | `string` |
| share.description | Event description, for social sharing | `string` |

**Example: Contoh Response - Gerakan Tanah by ID** (200 OK)

```json
{
  "success": true,
  "data": {
    "laporan": {
      "id": "65e862d6-9f63-4bca-9e76-f2088a01c3dc",
      "peta": null,
      "pelapor": "Iskandar, S.T.",
      "judul": "Laporan Pemeriksaan Lahan Relokasi  di Kecamatan Batahan, Kabupaten Mandailing Natal,  Provinsi Sumatera Utara",
      "local_date": "2026-11-25",
      "local_time": "12-21-00",
      "local_datetime": "2026-11-25 12:21:00",
      "time_zone": "WIB",
      "iso_datetime": "2026-11-25T12:21:00+07:00",
      "updated_at": "Diperbarui pada tanggal 25 November 2026, pukul 13:27:02 WIB",
      "tingkat_kerentanan": [],
      "deskripsi": "<p class=\"MsoNormal\"><span lang=\"IN\">Bersama ini kami sampaikan laporan hasil penyelidikan calon lahan relokasi/huntap di Kecamatan Batahan, Kabupaten Mandailing Natal, Provinsi Sumatera Utara berdasarkan surat dari Dinas Perumahan Rakyat dan Kawasan Permukiman Serta Pertanahan Kabupaten Mandailing ... [11612 chars trimmed]",
      "foto_sosialisasi": "https://vsi.esdm.go.id/data/api/files/d552f00f-a125-454d-a9b2-29071971d82d",
      "foto_kejadian": [
        "https://vsi.esdm.go.id/data/api/files/1ca4b669-c722-47b3-8db1-52c344ba5dd1",
        "https://vsi.esdm.go.id/data/api/files/73b1ccd9-e1fb-4185-97dc-22d6ac4b2eaa",
        "... 6 more item(s) trimmed"
      ]
    },
    "rekomendasi": [
      "<p class=\"MsoBodyText2\"><!-- [if !supportLists]--><strong><span lang=\"IN\">Kesimpulan dan Rekomendasi</span></strong></p>",
      "<p class=\"MsoBodyText2\"><strong><span lang=\"IN\">Kesimpulan</span></strong></p>",
      "... 28 more item(s) trimmed"
    ],
    "share": {
      "url": "https://magma.esdm.go.id/landslide/investigation/65e862d6-9f63-4bca-9e76-f2088a01c3dc/detail",
      "description": "<p class=\"MsoNormal\"><span lang=\"IN\">Bersama ini kami sampaikan laporan hasil penyelidikan calon lahan relokasi/huntap di Kecamatan Batahan, Kabupaten Mandailing Natal, Provinsi Sumatera Utara berdasarkan surat dari Dinas Perumahan Rakyat dan Kawasan Permukiman Serta Pertanahan Kabupaten Mandailing ... [11612 chars trimmed]"
    }
  }
}
```

#### Tanggapan Kejadian Terkini

```
GET {{url}}/api/v2/ground-movement/latest
```

This endpoint is used to give the detail of the latest ground-movement event report. Same response shape as **Gerakan Tanah by ID**. Every call increments that report's view count.

---

###### Responses

Fields inside `data`:

1. `laporan` — general information about the ground-movement report.
2. `rekomendasi` — given once a study and analysis of the event has been completed.
3. `share` — for social media sharing.

| Key | Overview | Value |
|---|---|---|
| laporan.id | Ground-movement report ID | `string(uuid)` |
| laporan.peta | URL to the Landslide Vulnerability Zone (ZKGT) map — **not yet implemented, currently always `null`** | `string\|null` |
| laporan.pelapor | Name of the person who filed the response | `string` |
| laporan.judul | Ground-movement response title | `string` |
| laporan.local_date | Event date in WIB, e.g. `2026-11-25` | `date:Y-m-d` |
| laporan.local_time | Event time in WIB, **dash-separated**, e.g. `12-21-00` | `string:H-i-s` |
| laporan.local_datetime | Event date and time in WIB, e.g. `2026-11-25 12:21:00` | `datetime:Y-m-d H:i:s` |
| laporan.time_zone | Time zone of the local fields; always `WIB` | `string` |
| laporan.iso_datetime | Event time, ISO 8601 with offset, e.g. `2026-11-25T12:21:00+07:00` | `datetime:Y-m-d\TH:i:sP` |
| laporan.updated_at | Response update time, narrative form (Indonesian), e.g. `Diperbarui pada tanggal 25 November 2026, pukul 13:27:02 WIB` | `string` |
| laporan.tingkat_kerentanan | Ground-movement vulnerability level — **not yet implemented, currently always an empty array `[]`** | `array` |
| laporan.deskripsi | Full report text (HTML), the same text shown on magma.esdm.go.id. Event responses: introduction, place and time, event type, impact, area condition and causative factor sections. Investigation reports: introduction, place and time and area condition | `string` |
| laporan.foto_sosialisasi | Community outreach photo URL (single photo, not a collection) | `string\|null` |
| laporan.foto_kejadian | Event photo URLs (collection) | `array\|null` |
| rekomendasi | Ground-movement event recommendation, as HTML fragments (one per line of the original text; join them in order to render) | `array\|null` |
| share.url | URL to the MAGMA Indonesia page for this event, for social sharing | `string` |
| share.description | Event description, for social sharing | `string` |

**Example: Contoh Response - Tanggapan Kejadian Terkini** (200 OK)

```json
{
  "success": true,
  "data": {
    "laporan": {
      "id": "65e862d6-9f63-4bca-9e76-f2088a01c3dc",
      "peta": null,
      "pelapor": "Iskandar, S.T.",
      "judul": "Laporan Pemeriksaan Lahan Relokasi  di Kecamatan Batahan, Kabupaten Mandailing Natal,  Provinsi Sumatera Utara",
      "local_date": "2026-11-25",
      "local_time": "12-21-00",
      "local_datetime": "2026-11-25 12:21:00",
      "time_zone": "WIB",
      "iso_datetime": "2026-11-25T12:21:00+07:00",
      "updated_at": "Diperbarui pada tanggal 25 November 2026, pukul 13:27:02 WIB",
      "tingkat_kerentanan": [],
      "deskripsi": "<p class=\"MsoNormal\"><span lang=\"IN\">Bersama ini kami sampaikan laporan hasil penyelidikan calon lahan relokasi/huntap di Kecamatan Batahan, Kabupaten Mandailing Natal, Provinsi Sumatera Utara berdasarkan surat dari Dinas Perumahan Rakyat dan Kawasan Permukiman Serta Pertanahan Kabupaten Mandailing ... [11612 chars trimmed]",
      "foto_sosialisasi": "https://vsi.esdm.go.id/data/api/files/d552f00f-a125-454d-a9b2-29071971d82d",
      "foto_kejadian": [
        "https://vsi.esdm.go.id/data/api/files/1ca4b669-c722-47b3-8db1-52c344ba5dd1",
        "https://vsi.esdm.go.id/data/api/files/73b1ccd9-e1fb-4185-97dc-22d6ac4b2eaa",
        "... 6 more item(s) trimmed"
      ]
    },
    "rekomendasi": [
      "<p class=\"MsoBodyText2\"><!-- [if !supportLists]--><strong><span lang=\"IN\">Kesimpulan dan Rekomendasi</span></strong></p>",
      "<p class=\"MsoBodyText2\"><strong><span lang=\"IN\">Kesimpulan</span></strong></p>",
      "... 28 more item(s) trimmed"
    ],
    "share": {
      "url": "https://magma.esdm.go.id/landslide/investigation/65e862d6-9f63-4bca-9e76-f2088a01c3dc/detail",
      "description": "<p class=\"MsoNormal\"><span lang=\"IN\">Bersama ini kami sampaikan laporan hasil penyelidikan calon lahan relokasi/huntap di Kecamatan Batahan, Kabupaten Mandailing Natal, Provinsi Sumatera Utara berdasarkan surat dari Dinas Perumahan Rakyat dan Kawasan Permukiman Serta Pertanahan Kabupaten Mandailing ... [11612 chars trimmed]"
    }
  }
}
```

#### Cari Tanggapan Kejadian

```
GET {{url}}/api/v2/ground-movement/filter?start_date=2026-01-01&end_date=2026-07-13&search=&province_id=&city_id=&page=1
```

Returns published event responses and investigation reports. Send a bearer JWT. All query parameters are optional and combine with AND.

###### Query parameters

| Key | Meaning |
|---|---|
| start_date | First event date, inclusive (YYYY-MM-DD). |
| end_date | Last event date, inclusive (YYYY-MM-DD). |
| search | Case-insensitive partial match on title, author, source, location names and report text, including migrated reports. Also searches event type, impact and cause on event responses, and hamlet, findings and report output on investigations. |
| province_id | Exact province ID from **Daftar Provinsi**. |
| city_id | Exact city or regency ID from the selected province's **Daftar Kabupaten dan Kota**. |
| page | Page number, starting at 1. Each page contains up to 15 reports. |

Example request

`GET {{url}}/api/v2/ground-movement/filter?start_date=2026-01-01&end_date=2026-07-13&province_id=32&city_id=3273&search=longsor`

---

###### Responses

Same shape as **Daftar Tanggapan Gerakan Tanah**:

1. Response has 3 main keys: `data`, `links`, and `meta`.
2. Each main key has its own subkeys.
3. `deskripsi`, `kerentanan` and `rekomendasi` are **plain-text excerpts**: HTML removed, cut at 300 characters with `…` appended when longer. The full text is on **Gerakan Tanah by ID** (use `id`).

| Key | Overview | Value |
|---|---|---|
| data | Ground-movement events matching the filter | `array` |
| links | 4 keys: 1. `first` — first page of data. 2. `last` — last page of data. 3. `prev` — previous page (`null` on the first page). 4. `next` — next page (`null` on the last page). | `object` |
| meta | Additional endpoint info: 1. `current_page` — current page 2. `from` — index of the first item on the current page. 3. `last_page` — last page number 4. `path` — API link for the current page. 5. `per_page` — items per page. 6. `to` — index of the last item on the current page 7. `total` — total item count. | `object` |

---

Fields inside `data`:

| Key | Overview | Value |
|---|---|---|
| id | Report ID (UUID); use it with **Gerakan Tanah by ID** | `string(uuid)` |
| judul | Ground-movement report title | `string` |
| pelapor | Report author name | `string` |
| local_datetime | Local time of the event | `datetime:Y-m-d H:i:s` |
| updated_at | Local time the report was last updated | `datetime:Y-m-d H:i:s` |
| time_zone | Indonesian time zone | `enum:WIB,WITA,WIT` |
| iso_datetime | Event time, ISO 8601 format | `datetime:Y-m-d\TH:i:sO` |
| latitude | Event latitude | `float` |
| longitude | Event longitude | `float` |
| provinsi | Province name | `string` |
| kabupaten_kota | Regency/city name | `string` |
| kecamatan | District name | `string` |
| kelurahan | Village/sub-district name | `string` |
| deskripsi | Short event description (plain-text excerpt, max 300 characters + `…`) | `string` |
| kerentanan | Area condition / vulnerability (plain-text excerpt, max 300 characters + `…`); `null` when not filled in | `string\|null` |
| rekomendasi | Recommendation (plain-text excerpt, max 300 characters + `…`). `null` means the response is still under field-team evaluation | `string\|null` |
| url | URL to the related report detail | `string` |
| thumbnail | Report thumbnail image URL; `null` when the report has none | `string` / `null` |
| share.url | URL to the MAGMA Indonesia page for this event, for social sharing | `string` |
| share.description | Event description, for social sharing | `string` |

**Example: Contoh Response - Cari Tanggapan Kejadian** (200 OK)

```json
{
  "data": [
    {
      "id": "fa0de4c1-f277-4a9f-9d0f-722688429466",
      "judul": "Laporan Penyelidikan Gerakan Tanah di Kecamatan Talaga, Kabupaten Majalengka, Provinsi Jawa Barat",
      "pelapor": "Syegi Lenarahmi Kunrat, S.Si., M.Sc.",
      "local_datetime": "2026-04-18 03:09:00",
      "updated_at": "2026-07-15 19:48:17",
      "time_zone": "WIB",
      "iso_datetime": "2026-04-18T03:09:00+07:00",
      "latitude": -7.016005,
      "longitude": 108.281668,
      "provinsi": "JAWA BARAT",
      "kabupaten_kota": "KABUPATEN MAJALENGKA",
      "kecamatan": "TALAGA",
      "kelurahan": "MARGAMUKTI",
      "deskripsi": "Bersama ini kami sampaikan Laporan Penyelidikan Pasca Bencana Gerakan Tanah di Kecamatan Talaga, Kab. Majalengka, Provinsi Jawa Barat, berdasarkan surat nomor 500.10.3.8/7/BPBD/2026 dari Badan Penanggulangan Bencana Daerah Kabupaten Majalengka pada tanggal 28 Maret 2026 perihal Permohonan Penelitian... [1 chars trimmed]",
      "kerentanan": null,
      "rekomendasi": null,
      "url": "https://vsi.esdm.go.id/data/api/v2/ground-movement/fa0de4c1-f277-4a9f-9d0f-722688429466",
      "thumbnail": "https://vsi.esdm.go.id/data/api/files/acd21e7a-02f2-4a72-ae4f-da13213dfe4f",
      "share": {
        "url": "https://magma.esdm.go.id/landslide/investigation/fa0de4c1-f277-4a9f-9d0f-722688429466/detail",
        "description": "Bersama ini kami sampaikan Laporan Penyelidikan Pasca Bencana Gerakan Tanah di Kecamatan Talaga, Kab. Majalengka, Provinsi Jawa Barat, berdasarkan surat nomor 500.10.3.8/7/BPBD/2026 dari Badan Penanggulangan Bencana Daerah Kabupaten Majalengka pada tanggal 28 Maret 2026 perihal Permohonan Penelitian... [1 chars trimmed]"
      }
    },
    {
      "id": "ac2b64c4-a4b1-4c16-82e9-68a15da5fa07",
      "judul": "Laporan Penyelidikan Gerakan Tanah  di Kecamatan Bantarujeg, Kabupaten Majalengka, Provinsi Jawa Barat",
      "pelapor": "Achmad Fathoni S.T.",
      "local_datetime": "2026-04-17 23:58:00",
      "updated_at": "2026-04-30 19:52:57",
      "time_zone": "WIB",
      "iso_datetime": "2026-04-17T23:58:00+07:00",
      "latitude": null,
      "longitude": null,
      "provinsi": null,
      "kabupaten_kota": null,
      "kecamatan": null,
      "kelurahan": null,
      "deskripsi": "Bersama ini kami sampaikan Laporan Penyelidikan Pasca Bencana Gerakan Tanah di Kecamatan Bantarujeg, Kab. Majalengka, Provinsi Jawa Barat, berdasarkan surat nomor 500.10.3.8/7/BPBD/2026 dari Badan Penanggulangan Bencana Daerah Kabupaten Majalengka pada tanggal 28 Maret 2026 perihal Permohonan…",
      "kerentanan": null,
      "rekomendasi": null,
      "url": "https://vsi.esdm.go.id/data/api/v2/ground-movement/ac2b64c4-a4b1-4c16-82e9-68a15da5fa07",
      "thumbnail": "https://vsi.esdm.go.id/data/api/files/f6db9bcf-318c-464e-a371-a2889a140cdd",
      "share": {
        "url": "https://magma.esdm.go.id/landslide/investigation/ac2b64c4-a4b1-4c16-82e9-68a15da5fa07/detail",
        "description": "Bersama ini kami sampaikan Laporan Penyelidikan Pasca Bencana Gerakan Tanah di Kecamatan Bantarujeg, Kab. Majalengka, Provinsi Jawa Barat, berdasarkan surat nomor 500.10.3.8/7/BPBD/2026 dari Badan Penanggulangan Bencana Daerah Kabupaten Majalengka pada tanggal 28 Maret 2026 perihal Permohonan…"
      }
    },
    "... 1 more item(s) trimmed"
  ],
  "links": {
    "first": "https://vsi.esdm.go.id/data/api/v2/ground-movement/filter?start_date=2026-01-01&end_date=2026-07-13&search=&province_id=&city_id=&page=1",
    "last": "https://vsi.esdm.go.id/data/api/v2/ground-movement/filter?start_date=2026-01-01&end_date=2026-07-13&search=&province_id=&city_id=&page=2",
    "prev": null,
    "next": "https://vsi.esdm.go.id/data/api/v2/ground-movement/filter?start_date=2026-01-01&end_date=2026-07-13&search=&province_id=&city_id=&page=2"
  },
  "meta": {
    "from": 1,
    "path": "https://vsi.esdm.go.id/data/api/v2/ground-movement/filter",
    "to": 15,
    "total": 20,
    "current_page": 1,
    "last_page": 2,
    "per_page": 15
  }
}
```

### Gempa Bumi

Contains: **Daftar Kajian Gempa Bumi**, **Gempa by ID**, **Kejadian Gempa Bumi Terkini**, **Cari Kejadian Gempa Bumi**

Earthquake and tsunami-potential studies published by PVMBG — felt earthquakes and any earthquake above magnitude 5.0. Each study covers magnitude (Richter), hypocenter depth, epicenter coordinates and location, intensity (MMI scale), tsunami potential, and — once complete — a recommendation. Endpoints cover the study list, a single study by id, the latest study, and a date-range search.

#### Daftar Kajian Gempa Bumi

```
GET {{url}}/api/v2/earthquake-tsunami
```

Gives the list of felt-earthquake and >5.0-magnitude earthquake studies. Sorted by most recent report.

---

###### Request Parameters

Example: `https://vsi.esdm.go.id/data/api/v2/earthquake-tsunami?page=10`

| Key | Overview | Value |
|---|---|---|
| page | Page number, starting at 1. Each page contains up to 15 reports. | `int`, optional, default `1` |

---

###### Responses

Notes on the response:

1. Response has 3 main keys: `data`, `links`, and `meta`.
2. Each main key has its own subkeys.

| Key | Overview | Value |
|---|---|---|
| data | All data related to the earthquake/tsunami studies | `array` |
| links | 4 keys: 1. `first` — first page of data. 2. `last` — last page of data. 3. `prev` — previous page (`null` on the first page). 4. `next` — next page (`null` on the last page). | `object` |
| meta | Additional endpoint info: 1. `current_page` — current page 2. `from` — index of the first item on the current page. 3. `last_page` — last page number 4. `path` — API link for the current page. 5. `per_page` — items per page. 6. `to` — index of the last item on the current page 7. `total` — total item count. | `object` |

---

Fields inside `data`:

| Key | Overview | Value |
|---|---|---|
| id | Report ID (UUID); use it with **Gempa by ID** | `string(uuid)` |
| judul | Earthquake/tsunami study title | `string` |
| deskripsi | Earthquake/tsunami study description (HTML) | `string` |
| rekomendasi | Recommendation based on the study (HTML) | `string` |
| date | Event time in WIB; same value as `local_datetime`, kept for legacy clients | `datetime:Y-m-d H:i:s` |
| local_datetime | Event time in WIB | `datetime:Y-m-d H:i:s` |
| time_zone | Time zone of `local_datetime`; always `WIB` | `string` |
| magnitude | Earthquake magnitude, Richter Scale (SR)[](https://magma.esdm.go.id/v1/edukasi/glossary/skala-richter) | `float` |
| kedalaman | Earthquake depth (hypocenter), kilometers | `float` |
| latitude | Earthquake latitude | `float` |
| longitude | Earthquake longitude | `float` |
| lokasi | Location description | `string` |
| kota_terdekat | Nearest city to the epicenter | `string` |
| zone | Same value as `time_zone` (always `WIB`), kept for legacy clients | `string` |
| intensitas | Earthquake intensity, MMI scale[](https://magma.esdm.go.id/v1/edukasi/glossary/skala-mmi-modified-mercally-intensity); `null` when not reported | `string\|null` |
| berpotensi_tsunami | Whether the earthquake has tsunami potential | `boolean` |
| url | API URL for the event detail | `string` |
| thumbnail | Earthquake map image URL; `null` when the report has no map (most reports before 2026) | `string` / `null` |
| share.url | URL to the MAGMA Indonesia page for this event, for social sharing | `string` |
| share.description | Event description, for social sharing | `string` |

**Example: Daftar Kajian Gempa Bumi** (200 OK)

```json
{
  "data": [
    {
      "id": "425e2970-1de8-4678-aeaa-f272f1b3d69d",
      "judul": "ANALISIS GEOLOGI KEJADIAN GEMPA BUMI DI 169 KM BARATLAUT TANIMBAR TANGGAL 2 November 2026",
      "deskripsi": "<p style=\"text-align: justify;\">Gempa bumi terjadi pada hari Senin, tanggal 02 November 2026, pukul 07:53:11 WIB. Berdasarkan data dari Badan Meteorologi, Klimatologi, dan Geofisika (BMKG), episenter gempa bumi terletak pada koordinat 7,08 LS &ndash; 130,07 BT, di Barat Laut Kepulauan Tanimbar, Prov... [431 chars trimmed]",
      "rekomendasi": "<p style=\"text-align: justify;\">1. Masyarakat diimbau untuk tetap tenang, mengikuti arahan serta informasi dari petugas BPBD setempat, dan tetap waspada dengan kejadian gempa bumi susulan. Jangan terpancing oleh isu yang tidak bertanggung jawab mengenai gempa bumi dan tsunami.</p>\n<p style=\"text-ali... [767 chars trimmed]",
      "date": "2026-11-02 07:53:11",
      "local_datetime": "2026-11-02 07:53:11",
      "time_zone": "WIB",
      "magnitude": 5.5,
      "kedalaman": 130.0,
      "latitude": -7.08,
      "longitude": 130.07,
      "lokasi": "TANIMBAR",
      "kota_terdekat": "169 km BaratLaut TANIMBAR",
      "zone": "WIB",
      "intensitas": null,
      "berpotensi_tsunami": false,
      "url": "https://vsi.esdm.go.id/data/api/v2/earthquake-tsunami/425e2970-1de8-4678-aeaa-f272f1b3d69d",
      "thumbnail": "https://vsi.esdm.go.id/data/api/files/f4d5bea8-9705-4184-8256-b0d372f8c38b",
      "share": {
        "url": "https://magma.esdm.go.id/earthquake/event-study/425e2970-1de8-4678-aeaa-f272f1b3d69d/detail",
        "description": "ANALISIS GEOLOGI KEJADIAN GEMPA BUMI DI 169 KM BARATLAUT TANIMBAR TANGGAL 2 November 2026"
      }
    },
    {
      "id": "15568987-2ef0-4fdc-a239-407f1e1ced86",
      "judul": "ANALISIS GEOLOGI KEJADIAN GEMPA BUMI DI 139 KM BARATLAUT TUAL-MALUKU TANGGAL 30 Oktober 2026",
      "deskripsi": "<p style=\"text-align: justify;\">Gempa bumi terjadi pada hari Jumat, tanggal 30 Oktober 2026, pukul 03:32:13 WIB. Berdasarkan data dari Badan Meteorologi, Klimatologi, dan Geofisika (BMKG), episenter gempa bumi terletak pada koordinat 4,4 LS &ndash; 132,49 BT, di Barat Laut Tual, Prov. Maluku. Gempa ... [74 chars trimmed]",
      "rekomendasi": "<p style=\"text-align: justify;\"><br />1. Masyarakat diimbau untuk tetap tenang, mengikuti arahan serta informasi dari petugas BPBD setempat, dan tetap waspada dengan kejadian gempa bumi susulan. Jangan terpancing oleh isu yang tidak bertanggung jawab mengenai gempa bumi dan tsunami.</p>\n<p style=\"te... [773 chars trimmed]",
      "date": "2026-10-30 03:32:13",
      "local_datetime": "2026-10-30 03:32:13",
      "time_zone": "WIB",
      "magnitude": 5.3,
      "kedalaman": 10.0,
      "latitude": -4.4,
      "longitude": 132.49,
      "lokasi": "TUAL-MALUKU",
      "kota_terdekat": "139 km BaratLaut TUAL-MALUKU",
      "zone": "WIB",
      "intensitas": null,
      "berpotensi_tsunami": false,
      "url": "https://vsi.esdm.go.id/data/api/v2/earthquake-tsunami/15568987-2ef0-4fdc-a239-407f1e1ced86",
      "thumbnail": "https://vsi.esdm.go.id/data/api/files/b4d5b73c-1c3b-4506-9f45-6bd8cbd9eb47",
      "share": {
        "url": "https://magma.esdm.go.id/earthquake/event-study/15568987-2ef0-4fdc-a239-407f1e1ced86/detail",
        "description": "ANALISIS GEOLOGI KEJADIAN GEMPA BUMI DI 139 KM BARATLAUT TUAL-MALUKU TANGGAL 30 Oktober 2026"
      }
    },
    "... 13 more item(s) trimmed"
  ],
  "links": {
    "first": "https://vsi.esdm.go.id/data/api/v2/earthquake-tsunami?page=1",
    "last": "https://vsi.esdm.go.id/data/api/v2/earthquake-tsunami?page=51",
    "prev": null,
    "next": "https://vsi.esdm.go.id/data/api/v2/earthquake-tsunami?page=2"
  },
  "meta": {
    "from": 1,
    "path": "https://vsi.esdm.go.id/data/api/v2/earthquake-tsunami",
    "to": 15,
    "total": 754,
    "current_page": 1,
    "last_page": 51,
    "per_page": 15
  }
}
```

#### Gempa by ID

```
GET {{url}}/api/v2/earthquake-tsunami/425e2970-1de8-4678-aeaa-f272f1b3d69d
```

This endpoint is used to view an earthquake/tsunami study report's detail by report ID.

---

###### URL variable

Example: `https://vsi.esdm.go.id/data/api/v2/earthquake-tsunami/{id}`

`id` is the report ID (field `id` on **Daftar Kajian Gempa Bumi**), so the URL becomes:
`https://vsi.esdm.go.id/data/api/v2/earthquake-tsunami/425e2970-1de8-4678-aeaa-f272f1b3d69d`

Replace the ID at the end of this request's URL to look up another report.

| Key | Overview | Value |
|---|---|---|
| id | Earthquake study ID | `string(uuid)` |

Errors: `404` if `id` is not found.

---

##### Responses

Fields inside `data` (same shape as one item in **Daftar Kajian Gempa Bumi**):

| Key | Overview | Value |
|---|---|---|
| id | Report ID (UUID) | `string(uuid)` |
| judul | Earthquake/tsunami study title | `string` |
| deskripsi | Earthquake/tsunami study description (HTML) | `string` |
| rekomendasi | Recommendation based on the study (HTML) | `string` |
| date | Event time in WIB; same value as `local_datetime`, kept for legacy clients | `datetime:Y-m-d H:i:s` |
| local_datetime | Event time in WIB | `datetime:Y-m-d H:i:s` |
| time_zone | Time zone of `local_datetime`; always `WIB` | `string` |
| magnitude | Earthquake magnitude, Richter Scale (SR)[](https://magma.esdm.go.id/v1/edukasi/glossary/skala-richter) | `float` |
| kedalaman | Earthquake depth (hypocenter), kilometers | `float` |
| latitude | Earthquake latitude | `float` |
| longitude | Earthquake longitude | `float` |
| lokasi | Location description | `string` |
| kota_terdekat | Nearest city to the epicenter | `string` |
| zone | Same value as `time_zone` (always `WIB`), kept for legacy clients | `string` |
| intensitas | Earthquake intensity, MMI scale[](https://magma.esdm.go.id/v1/edukasi/glossary/skala-mmi-modified-mercally-intensity); `null` when not reported | `string\|null` |
| berpotensi_tsunami | Whether the earthquake has tsunami potential | `boolean` |
| url | API URL for the event detail | `string` |
| thumbnail | Earthquake map image URL; `null` when the report has no map (most reports before 2026) | `string` / `null` |
| share.url | URL to the MAGMA Indonesia page for this event, for social sharing | `string` |
| share.description | Event description, for social sharing | `string` |

**Example: Gempa by ID** (200 OK)

```json
{
  "success": true,
  "data": {
    "id": "425e2970-1de8-4678-aeaa-f272f1b3d69d",
    "judul": "ANALISIS GEOLOGI KEJADIAN GEMPA BUMI DI 169 KM BARATLAUT TANIMBAR TANGGAL 2 November 2026",
    "deskripsi": "<p style=\"text-align: justify;\">Gempa bumi terjadi pada hari Senin, tanggal 02 November 2026, pukul 07:53:11 WIB. Berdasarkan data dari Badan Meteorologi, Klimatologi, dan Geofisika (BMKG), episenter gempa bumi terletak pada koordinat 7,08 LS &ndash; 130,07 BT, di Barat Laut Kepulauan Tanimbar, Prov... [431 chars trimmed]",
    "rekomendasi": "<p style=\"text-align: justify;\">1. Masyarakat diimbau untuk tetap tenang, mengikuti arahan serta informasi dari petugas BPBD setempat, dan tetap waspada dengan kejadian gempa bumi susulan. Jangan terpancing oleh isu yang tidak bertanggung jawab mengenai gempa bumi dan tsunami.</p>\n<p style=\"text-ali... [767 chars trimmed]",
    "date": "2026-11-02 07:53:11",
    "local_datetime": "2026-11-02 07:53:11",
    "time_zone": "WIB",
    "magnitude": 5.5,
    "kedalaman": 130.0,
    "latitude": -7.08,
    "longitude": 130.07,
    "lokasi": "TANIMBAR",
    "kota_terdekat": "169 km BaratLaut TANIMBAR",
    "zone": "WIB",
    "intensitas": null,
    "berpotensi_tsunami": false,
    "url": "https://vsi.esdm.go.id/data/api/v2/earthquake-tsunami/425e2970-1de8-4678-aeaa-f272f1b3d69d",
    "thumbnail": "https://vsi.esdm.go.id/data/api/files/f4d5bea8-9705-4184-8256-b0d372f8c38b",
    "share": {
      "url": "https://magma.esdm.go.id/earthquake/event-study/425e2970-1de8-4678-aeaa-f272f1b3d69d/detail",
      "description": "ANALISIS GEOLOGI KEJADIAN GEMPA BUMI DI 169 KM BARATLAUT TANIMBAR TANGGAL 2 November 2026"
    }
  }
}
```

#### Kejadian Gempa Bumi Terkini

```
GET {{url}}/api/v2/earthquake-tsunami/latest
```

Shows the latest earthquake study. Response is stored in `data` (same shape as one item in **Daftar Kajian Gempa Bumi**), covering:

---

###### Responses

| Key | Overview | Value |
|---|---|---|
| id | Report ID (UUID) | `string(uuid)` |
| judul | Earthquake/tsunami study title | `string` |
| deskripsi | Earthquake/tsunami study description (HTML) | `string` |
| rekomendasi | Recommendation based on the study (HTML) | `string` |
| date | Event time in WIB; same value as `local_datetime`, kept for legacy clients | `datetime:Y-m-d H:i:s` |
| local_datetime | Event time in WIB | `datetime:Y-m-d H:i:s` |
| time_zone | Time zone of `local_datetime`; always `WIB` | `string` |
| magnitude | Earthquake magnitude, Richter Scale (SR)[](https://magma.esdm.go.id/v1/edukasi/glossary/skala-richter) | `float` |
| kedalaman | Earthquake depth (hypocenter), kilometers | `float` |
| latitude | Earthquake latitude | `float` |
| longitude | Earthquake longitude | `float` |
| lokasi | Location description | `string` |
| kota_terdekat | Nearest city to the epicenter | `string` |
| zone | Same value as `time_zone` (always `WIB`), kept for legacy clients | `string` |
| intensitas | Earthquake intensity, MMI scale[](https://magma.esdm.go.id/v1/edukasi/glossary/skala-mmi-modified-mercally-intensity); `null` when not reported | `string\|null` |
| berpotensi_tsunami | Whether the earthquake has tsunami potential | `boolean` |
| url | API URL for the event detail | `string` |
| thumbnail | Earthquake map image URL; `null` when the report has no map (most reports before 2026) | `string` / `null` |
| share.url | URL to the MAGMA Indonesia page for this event, for social sharing | `string` |
| share.description | Event description, for social sharing | `string` |

**Example: Kejadian Gempa Bumi Terkini** (200 OK)

```json
{
  "success": true,
  "data": {
    "id": "425e2970-1de8-4678-aeaa-f272f1b3d69d",
    "judul": "ANALISIS GEOLOGI KEJADIAN GEMPA BUMI DI 169 KM BARATLAUT TANIMBAR TANGGAL 2 November 2026",
    "deskripsi": "<p style=\"text-align: justify;\">Gempa bumi terjadi pada hari Senin, tanggal 02 November 2026, pukul 07:53:11 WIB. Berdasarkan data dari Badan Meteorologi, Klimatologi, dan Geofisika (BMKG), episenter gempa bumi terletak pada koordinat 7,08 LS &ndash; 130,07 BT, di Barat Laut Kepulauan Tanimbar, Prov... [431 chars trimmed]",
    "rekomendasi": "<p style=\"text-align: justify;\">1. Masyarakat diimbau untuk tetap tenang, mengikuti arahan serta informasi dari petugas BPBD setempat, dan tetap waspada dengan kejadian gempa bumi susulan. Jangan terpancing oleh isu yang tidak bertanggung jawab mengenai gempa bumi dan tsunami.</p>\n<p style=\"text-ali... [767 chars trimmed]",
    "date": "2026-11-02 07:53:11",
    "local_datetime": "2026-11-02 07:53:11",
    "time_zone": "WIB",
    "magnitude": 5.5,
    "kedalaman": 130.0,
    "latitude": -7.08,
    "longitude": 130.07,
    "lokasi": "TANIMBAR",
    "kota_terdekat": "169 km BaratLaut TANIMBAR",
    "zone": "WIB",
    "intensitas": null,
    "berpotensi_tsunami": false,
    "url": "https://vsi.esdm.go.id/data/api/v2/earthquake-tsunami/425e2970-1de8-4678-aeaa-f272f1b3d69d",
    "thumbnail": "https://vsi.esdm.go.id/data/api/files/f4d5bea8-9705-4184-8256-b0d372f8c38b",
    "share": {
      "url": "https://magma.esdm.go.id/earthquake/event-study/425e2970-1de8-4678-aeaa-f272f1b3d69d/detail",
      "description": "ANALISIS GEOLOGI KEJADIAN GEMPA BUMI DI 169 KM BARATLAUT TANIMBAR TANGGAL 2 November 2026"
    }
  }
}
```

#### Cari Kejadian Gempa Bumi

```
GET {{url}}/api/v2/earthquake-tsunami/filter?start_date=2026-10-01&end_date=2026-10-31&search=&page=1
```

Returns earthquakes with a published analysis. Send a bearer JWT. All query parameters are optional and combine with AND.

###### Query parameters

| Key | Meaning |
|---|---|
| start_date | First earthquake date in WIB, inclusive (YYYY-MM-DD). |
| end_date | Last earthquake date in WIB, inclusive (YYYY-MM-DD). |
| search | Case-insensitive partial match on the affected area or region. |
| page | Page number, starting at 1. Each page contains up to 15 reports. |

Example request

`GET {{url}}/api/v2/earthquake-tsunami/filter?search=Bandung&start_date=2024-12-19&end_date=2025-01-06`

---

###### Responses

Same shape as **Daftar Kajian Gempa Bumi**:

1. Response has 3 main keys: `data`, `links`, and `meta`.
2. Each main key has its own subkeys.

| Key | Overview | Value |
|---|---|---|
| data | Earthquake studies matching the filter | `array` |
| links | 4 keys: 1. `first` — first page of data. 2. `last` — last page of data. 3. `prev` — previous page (`null` on the first page). 4. `next` — next page (`null` on the last page). | `object` |
| meta | Additional endpoint info: 1. `current_page` — current page 2. `from` — index of the first item on the current page. 3. `last_page` — last page number 4. `path` — API link for the current page. 5. `per_page` — items per page. 6. `to` — index of the last item on the current page 7. `total` — total item count. | `object` |

---

Fields inside `data`:

| Key | Overview | Value |
|---|---|---|
| id | Report ID (UUID); use it with **Gempa by ID** | `string(uuid)` |
| judul | Earthquake/tsunami study title | `string` |
| deskripsi | Earthquake/tsunami study description (HTML) | `string` |
| rekomendasi | Recommendation based on the study (HTML) | `string` |
| date | Event time in WIB; same value as `local_datetime`, kept for legacy clients | `datetime:Y-m-d H:i:s` |
| local_datetime | Event time in WIB | `datetime:Y-m-d H:i:s` |
| time_zone | Time zone of `local_datetime`; always `WIB` | `string` |
| magnitude | Earthquake magnitude, Richter Scale (SR)[](https://magma.esdm.go.id/v1/edukasi/glossary/skala-richter) | `float` |
| kedalaman | Earthquake depth (hypocenter), kilometers | `float` |
| latitude | Earthquake latitude | `float` |
| longitude | Earthquake longitude | `float` |
| lokasi | Location description | `string` |
| kota_terdekat | Nearest city to the epicenter | `string` |
| zone | Same value as `time_zone` (always `WIB`), kept for legacy clients | `string` |
| intensitas | Earthquake intensity, MMI scale[](https://magma.esdm.go.id/v1/edukasi/glossary/skala-mmi-modified-mercally-intensity); `null` when not reported | `string\|null` |
| berpotensi_tsunami | Whether the earthquake has tsunami potential | `boolean` |
| url | API URL for the event detail | `string` |
| thumbnail | Earthquake map image URL; `null` when the report has no map (most reports before 2026) | `string` / `null` |
| share.url | URL to the MAGMA Indonesia page for this event, for social sharing | `string` |
| share.description | Event description, for social sharing | `string` |

**Example: Cari Kejadian Gempa Bumi** (200 OK)

```json
{
  "data": [
    {
      "id": "15568987-2ef0-4fdc-a239-407f1e1ced86",
      "judul": "ANALISIS GEOLOGI KEJADIAN GEMPA BUMI DI 139 KM BARATLAUT TUAL-MALUKU TANGGAL 30 Oktober 2026",
      "deskripsi": "<p style=\"text-align: justify;\">Gempa bumi terjadi pada hari Jumat, tanggal 30 Oktober 2026, pukul 03:32:13 WIB. Berdasarkan data dari Badan Meteorologi, Klimatologi, dan Geofisika (BMKG), episenter gempa bumi terletak pada koordinat 4,4 LS &ndash; 132,49 BT, di Barat Laut Tual, Prov. Maluku. Gempa ... [74 chars trimmed]",
      "rekomendasi": "<p style=\"text-align: justify;\"><br />1. Masyarakat diimbau untuk tetap tenang, mengikuti arahan serta informasi dari petugas BPBD setempat, dan tetap waspada dengan kejadian gempa bumi susulan. Jangan terpancing oleh isu yang tidak bertanggung jawab mengenai gempa bumi dan tsunami.</p>\n<p style=\"te... [773 chars trimmed]",
      "date": "2026-10-30 03:32:13",
      "local_datetime": "2026-10-30 03:32:13",
      "time_zone": "WIB",
      "magnitude": 5.3,
      "kedalaman": 10.0,
      "latitude": -4.4,
      "longitude": 132.49,
      "lokasi": "TUAL-MALUKU",
      "kota_terdekat": "139 km BaratLaut TUAL-MALUKU",
      "zone": "WIB",
      "intensitas": null,
      "berpotensi_tsunami": false,
      "url": "https://vsi.esdm.go.id/data/api/v2/earthquake-tsunami/15568987-2ef0-4fdc-a239-407f1e1ced86",
      "thumbnail": "https://vsi.esdm.go.id/data/api/files/b4d5b73c-1c3b-4506-9f45-6bd8cbd9eb47",
      "share": {
        "url": "https://magma.esdm.go.id/earthquake/event-study/15568987-2ef0-4fdc-a239-407f1e1ced86/detail",
        "description": "ANALISIS GEOLOGI KEJADIAN GEMPA BUMI DI 139 KM BARATLAUT TUAL-MALUKU TANGGAL 30 Oktober 2026"
      }
    },
    {
      "id": "21f084fb-76f3-434c-bfe4-83702ed6c77f",
      "judul": "ANALISIS GEOLOGI KEJADIAN GEMPA BUMI DI 201 KM BARATLAUT TANIMBAR TANGGAL 29 Oktober 2026",
      "deskripsi": "<p style=\"text-align: justify;\">Gempa bumi terjadi pada hari Kamis, tanggal 29 Oktober 2026, pukul 05:06:47 WIB. Berdasarkan data dari Badan Meteorologi, Klimatologi, dan Geofisika (BMKG), episenter gempa bumi terletak pada koordinat 6,34 LS &ndash; 130,52 BT, di Barat Laut Kepulauan Tanimbar, Prov.... [436 chars trimmed]",
      "rekomendasi": "<ol>\n<li style=\"text-align: justify;\">Masyarakat diimbau untuk tetap tenang, mengikuti arahan serta informasi dari petugas BPBD setempat, dan tetap waspada dengan kejadian gempa bumi susulan. Jangan terpancing oleh isu yang tidak bertanggung jawab mengenai gempa bumi dan tsunami.</li>\n<li style=\"tex... [758 chars trimmed]",
      "date": "2026-10-29 05:06:47",
      "local_datetime": "2026-10-29 05:06:47",
      "time_zone": "WIB",
      "magnitude": 6.4,
      "kedalaman": 160.0,
      "latitude": -6.34,
      "longitude": 130.52,
      "lokasi": "TANIMBAR",
      "kota_terdekat": "201 km BaratLaut TANIMBAR",
      "zone": "WIB",
      "intensitas": null,
      "berpotensi_tsunami": false,
      "url": "https://vsi.esdm.go.id/data/api/v2/earthquake-tsunami/21f084fb-76f3-434c-bfe4-83702ed6c77f",
      "thumbnail": "https://vsi.esdm.go.id/data/api/files/190e2a28-108a-45ea-a4f8-63920e09b0d4",
      "share": {
        "url": "https://magma.esdm.go.id/earthquake/event-study/21f084fb-76f3-434c-bfe4-83702ed6c77f/detail",
        "description": "ANALISIS GEOLOGI KEJADIAN GEMPA BUMI DI 201 KM BARATLAUT TANIMBAR TANGGAL 29 Oktober 2026"
      }
    },
    "... 11 more item(s) trimmed"
  ],
  "links": {
    "first": "https://vsi.esdm.go.id/data/api/v2/earthquake-tsunami/filter?start_date=2026-10-01&end_date=2026-10-31&search=&page=1",
    "last": "https://vsi.esdm.go.id/data/api/v2/earthquake-tsunami/filter?start_date=2026-10-01&end_date=2026-10-31&search=&page=1",
    "prev": null,
    "next": null
  },
  "meta": {
    "from": 1,
    "path": "https://vsi.esdm.go.id/data/api/v2/earthquake-tsunami/filter",
    "to": 13,
    "total": 13,
    "current_page": 1,
    "last_page": 1,
    "per_page": 15
  }
}
```

### Geohazard Dashboard

Contains: **Tingkat Aktivitas Gunung Api**, **Rekomendasi Teknis**, **Statistics**

Pre-aggregated summaries for dashboard/homepage use, re-serving data that also exists per-domain elsewhere in this collection: current volcano activity levels (counts and volcano names per level), `Rekomendasi Teknis` — the latest technical recommendation specifically, not any latest item — across all three hazard domains (press release, ground movement, earthquake) in one call, and a count of VAR/VEN/VONA reports published in a given lookback period.

#### Tingkat Aktivitas Gunung Api

```
GET {{url}}/api/v2/geohazard-dashboard/gunung-api
```

Shows a summary of the number of volcanoes per current activity level — same data as Tingkat Aktivitas Gunung Api in the Gunung Api folder, re-served for dashboard use.

###### Response

| Key | Overview | Value |
|---|---|---|
| url | Not used by this endpoint, always an empty string | `string` |
| latest | Summary per activity level. Always 4 entries, one per level (a level with no volcano has `jumlah` `0` and an empty list) | `array` |
| latest[].level | Volcano activity level, `1` (lowest) to `4` (highest) | `int` |
| latest[].status | Activity level label, e.g. `Level I (Normal)`, `Level II (Waspada)`, `Level III (Siaga)`, `Level IV (Awas)` | `string` |
| latest[].jumlah | Number of volcanoes at this activity level | `int` |
| latest[].daftar_gunungapi | Names of volcanoes at this activity level | `array` of `string` |

**Example: Tingkat Aktivitas Gunung Api** (200 OK)

```json
{
  "url": "",
  "latest": [
    {
      "level": 1,
      "status": "Level I (Normal)",
      "jumlah": 42,
      "daftar_gunungapi": [
        "Agung",
        "Ambang",
        "... 40 more item(s) trimmed"
      ]
    },
    {
      "level": 2,
      "status": "Level II (Waspada)",
      "jumlah": 25,
      "daftar_gunungapi": [
        "Anak Krakatau",
        "Anak Ranakah",
        "... 23 more item(s) trimmed"
      ]
    },
    "... 2 more item(s) trimmed"
  ]
}
```

#### Rekomendasi Teknis

```
GET {{url}}/api/v2/geohazard-dashboard/rektek
```

This endpoint is used to get a summary of the latest technical recommendations across 3 domains: latest press release, latest ground-movement response, and latest earthquake geological analysis. Any of these keys can be `null` if that domain has never had published data.

###### Response

The response is a plain JSON object with `lapsus`, `gerakan-tanah` and `analisis-geologi` at the top level — **no**`success`/`data` wrapper. Note the keys use hyphens, not underscores.

| Key | Overview | Value |
|---|---|---|
| lapsus.date | Publication date of the latest press release, `Y-m-d H:i:s` | `string\|null` |
| lapsus.context | Title of the latest press release | `string\|null` |
| lapsus.url | URL to the latest press release on MAGMA Indonesia | `string\|null` |
| gerakan-tanah.date | Date of the latest ground-movement event (response or investigation, whichever is newer), `Y-m-d H:i:s` | `string\|null` |
| gerakan-tanah.context | Title of the latest ground-movement event | `string\|null` |
| gerakan-tanah.url | URL to the latest ground-movement event detail | `string\|null` |
| analisis-geologi.date | Date of the latest earthquake study, `Y-m-d H:i:s` | `string\|null` |
| analisis-geologi.context | Title of the latest earthquake study | `string\|null` |
| analisis-geologi.url | URL to the latest earthquake study | `string\|null` |

**Example: Rekomendasi Teknis** (200 OK)

```json
{
  "lapsus": {
    "date": "2026-10-16 12:00:00",
    "context": "LAPORAN EVALUASI ANALISIS GEOLOGI GEMPA BUMI MERUSAK DI KABUPATEN SUKABUMI, PROVINSI JAWA BARAT TANGGAL 15 OKTOBER 2026",
    "url": "https://vsi.esdm.go.id/press-release/laporan-khusus-analisis-geologi-gempa-bumi-merusak-di-kabupaten-sukabumi-provinsi-jawa-barat-tanggal-15-oktober-2026"
  },
  "gerakan-tanah": {
    "date": "2026-11-25 12:21:00",
    "context": "Laporan Pemeriksaan Lahan Relokasi  di Kecamatan Batahan, Kabupaten Mandailing Natal,  Provinsi Sumatera Utara",
    "url": "https://vsi.esdm.go.id/tanggapan-kejadian/laporan-pemeriksaan-lahan-relokasi-di-kecamatan-batahan-kabupaten-mandailing-natal-provinsi-sumatera-utara"
  },
  "analisis-geologi": {
    "date": "2026-11-02 07:53:11",
    "context": "ANALISIS GEOLOGI KEJADIAN GEMPA BUMI DI BARAT LAUT KEPULAUAN TANIMBAR, PROV. MALUKU, TANGGAL 02 NOVEMBER 2026",
    "url": "https://vsi.esdm.go.id/kajian-kejadian/analisis-geologi-kejadian-gempa-bumi-di-barat-laut-kepulauan-tanimbar-prov-maluku-tanggal-02-november-2026"
  }
}
```

#### Statistics

```
GET {{url}}/api/v2/geohazard-dashboard/statistics?period=1
```

This endpoint is used to get the number of reports (VAR, VEN, VONA) published in the last N days.

###### Parameters

| Key | Overview | Value |
|---|---|---|
| period | Number of days to look back (today counts as day 1) | `int`, optional, default `1`, minimum `1` |

###### Response

The response is a plain JSON object with the three counts at the top level — **no**`success`/`data` wrapper.

| Key | Overview | Value |
|---|---|---|
| var | Number of Volcano Activity Reports (VAR) published in the period | `int` |
| ven | Number of Volcano Eruption Notices (VEN) published in the period | `int` |
| vona | Number of VONAs published in the period | `int` |

**Example: Statistics** (200 OK)

```json
{
  "var": 127,
  "ven": 15,
  "vona": 11
}
```

### Wilayah Administratif

#### Daftar Provinsi

```
GET {{url}}/api/v2/area/provinces
```

Lists provinces alphabetically. Use the selected province ID in the city and regency request. Send a bearer JWT. The response contains success and a data array of {id, name} objects. Both fields are strings.

**Example: Contoh Response - Daftar Provinsi** (200 OK)

```json
{
  "success": true,
  "data": [
    {
      "id": "11",
      "name": "ACEH"
    },
    {
      "id": "51",
      "name": "BALI"
    },
    "... 36 more item(s) trimmed"
  ]
}
```

#### Daftar Kabupaten dan Kota

```
GET {{url}}/api/v2/area/provinces/11/cities
```

Path: `/api/v2/area/provinces/{province_id}/cities`. `province_id` is a string ID from Daftar Provinsi; this request uses `11` (Aceh) — replace it in the URL, e.g. `32` for Jawa Barat. Lists only cities and regencies of that province, sorted by name. An unknown province returns an empty list. Send a bearer JWT. The response contains success and a data array of {id, name} objects. Both fields are strings.

**Example: Contoh Response - Daftar Kabupaten dan Kota** (200 OK)

```json
{
  "success": true,
  "data": [
    {
      "id": "1107",
      "name": "KABUPATEN ACEH BARAT"
    },
    {
      "id": "1112",
      "name": "KABUPATEN ACEH BARAT DAYA"
    },
    "... 21 more item(s) trimmed"
  ]
}
```

#### Daftar Kecamatan

```
GET {{url}}/api/v2/area/cities/1107/districts
```

Path: `/api/v2/area/cities/{city_id}/districts`. `city_id` is a string ID from Daftar Kabupaten dan Kota; this request uses `1107` (Kabupaten Aceh Barat) — replace it in the URL, e.g. `3273` for Kota Bandung. Lists only districts of that city or regency, sorted by name. An unknown city returns an empty list. Send a bearer JWT. The response contains success and a data array of {id, name} objects. Both fields are strings.

**Example: Contoh Response - Daftar Kecamatan** (200 OK)

```json
{
  "success": true,
  "data": [
    {
      "id": "1107062",
      "name": "ARONGAN LAMBALEK"
    },
    {
      "id": "1107061",
      "name": "BUBON"
    },
    "... 10 more item(s) trimmed"
  ]
}
```

## Geospatial API

Contains: **Geohazard Location Awareness**, **WMS Layer**, **Workspaces & Layers**

Map-facing endpoints, independent of the `/api/v2` hazard-report endpoints above and requiring no Bearer token. **Geohazard Location Awareness** is a point-in-polygon lookup: given a coordinate, it returns the administrative area and any hazard zones (volcano, ground movement, earthquake, tsunami) that point falls inside. **WMS Layer** is a passthrough proxy to PVMBG's GeoServer (GetMap/GetFeatureInfo/GetLegendGraphic) for rendering hazard map tiles; **Workspaces & Layers** lists the GeoServer workspaces available through this proxy so a client doesn't have to hardcode them — full layer names are provided to requesting institutions through a separate official channel.

### Developer Integration

`WMS Layer` is meant to sit behind a WMS-aware map client, not be called by hand — let the client compute `bbox`/`width`/`height` per pan/zoom. Both samples below use `stakeholder_pvmbg:Jabar_Zonasi`, the layer captured in this collection's own `WMS Layer` example; swap in any `workspace:layer_name` from `Workspaces & Layers`.

**Leaflet** (`L.tileLayer.wms` forwards any option it doesn't recognize straight through as a query param, which is how `tiled` reaches the request):

```
const map = L.map('map').setView([-6.2, 106.8], 8);

L.tileLayer.wms('{{url}}/api/public/geohazard/map-layer/wms', {
  layers: 'stakeholder_pvmbg:Jabar_Zonasi',
  format: 'image/png',
  transparent: true,
  version: '1.1.1',   // this endpoint requires 1.1.1 — see "requires" above
  tiled: true,         // GWC tiling hint, required — passed through as an extra param
}).addTo(map);

```

**Mapbox GL JS** (raster source; `{bbox-epsg-3857}` is substituted per tile by Mapbox GL itself):

```
map.on('load', () => {
  map.addSource('pvmbg-wms', {
    type: 'raster',
    tiles: [
      '{{url}}/api/public/geohazard/map-layer/wms' +
      '?service=WMS&request=GetMap&version=1.1.1&tiled=true' +
      '&layers=stakeholder_pvmbg:Jabar_Zonasi&styles=&format=image/png&transparent=true' +
      '&srs=EPSG:3857&width=256&height=256&bbox={bbox-epsg-3857}'
    ],
    tileSize: 256,
  });

  map.addLayer({ id: 'pvmbg-wms-layer', type: 'raster', source: 'pvmbg-wms' });
});

```

Neither client needs a token — this endpoint is public. A `404` from either map still just means an unknown layer or a misaligned bbox, not an auth failure.

### Geohazard Location Awareness

```
GET {{url}}/api/public/geohazard/my-location?lat=-7.542&lng=110.446
```

Auth: none

No auth required. Point-in-polygon hazard lookup — given a coordinate, returns the administrative area (province/regency) and any hazard zones (volcano, ground movement, earthquake, tsunami) it falls inside.

#### Params

| Param | Required | Range |
|---|---|---|
| `lat` | yes | -11.5 to 6.5 |
| `lng` | yes | 94.5 to 141.5 |

Range covers Indonesia. Out-of-range or missing values return `400`.

#### Response

```
{
  "success": true,
  "data": {
    "provinsi": "JAWA TENGAH",
    "kab_kota": "MAGELANG",
    "volcano": { "id": 254, "namobj": "MERAPI", "...": "..." },
    "volcano_advisory": null,
    "ground_movement": { "unsur": "Tinggi", "...": "..." },
    "earthquake": { "kelas": "Kawasan Rawan Bencana Gempabumi Rendah", "...": "..." },
    "tsunami": null
  }
}

```

Each hazard field (`volcano`, `volcano_advisory`, `ground_movement`, `earthquake`, `tsunami`) is `null` when the coordinate falls outside that hazard's mapped zones.

| Key | Overview |
|---|---|
| `provinsi` / `kab_kota` | Province and regency/city the point falls in |
| `volcano` | Volcano Disaster-Prone Area (KRB). `namobj` = volcano name, `indga` = KRB level (`1`–`3`, higher is more dangerous), `remark` = description of the zone |
| `volcano_advisory` | Modelled/predicted volcano overlay that is **not** a KRB zone (e.g. "Pemodelan Lahar", "Prakiraan Rombakan"; `indga` = `0`). Provisional: show its `remark`, which carries the "survei deliniasi akurat masih berlangsung" disclaimer, and never present it as a KRB level |
| `ground_movement` | Ground-movement vulnerability zone. `unsur` = level (e.g. `Tinggi`), `keterangan` = description, `wilayah` / `zona` = area and zone name |
| `earthquake` | Earthquake Disaster-Prone Area. `kelas` = class name, `namobj` = description (MMI range), `krbid` = class ID |
| `tsunami` | Tsunami Disaster-Prone Area. `unsur` = level, `wilayah` = area, `tahun` = map year |

The remaining keys inside each hazard object (`id`, `objectid`, `object_id1`, `fcode`, `lcode`) are the source map-layer's own feature IDs and codes, passed through as-is; they identify the polygon and carry no meaning for display.

#### Rate limit

60 requests/second per caller IP. Exceeding it returns `429`:

```
{ "success": false, "message": "Too many requests, please try again shortly" }

```

**Example: Response - My Location** (200 OK)

```json
{
  "success": true,
  "data": {
    "provinsi": "JAWA TENGAH",
    "kab_kota": "MAGELANG",
    "volcano": {
      "id": 254,
      "object_id1": 462,
      "namobj": "MERAPI",
      "fcode": "MB03050240",
      "lcode": "0703",
      "remark": "sering terlanda aliran awan panas, aliran lava, guguran batu pijar, gas beracun, dan lontaran batu pijar",
      "indga": 3
    },
    "volcano_advisory": null,
    "ground_movement": {
      "id": 60428,
      "objectid": 107515,
      "unsur": "Tinggi",
      "keterangan": "Daerah yang mempunyai tingkat kerentanan tinggi untuk terkena gerakan tanah. Pada Zona ini sering terjadi sering terjadi gerakan tanah, sedangkan gerakan tanah lama dan gerakan tanah baru masih aktif bergerak, akibat curah hujan yang tinggi dan erosi ku*",
      "wilayah": "Jawa Tengah",
      "zona": "004",
      "lcode": "MB03050260"
    },
    "earthquake": {
      "objectid": 3,
      "krbid": "204",
      "kelas": "Kawasan Rawan Bencana Gempabumi Rendah",
      "namobj": "Kawasan berpotensi terlanda goncangan gempabumi dengan skala intensitas antara V-VI MMI (Modified Mercally Intensity).",
      "lcode": "0204",
      "fcode": "MB03050120"
    },
    "tsunami": null
  }
}
```

### WMS Layer

```
GET {{url}}/api/public/geohazard/map-layer/wms?service=WMS&request=GetMap&layers=stakeholder_pvmbg:Jabar_Zonasi&styles=&format=image/png&transparent=true&version=1.1.1&tiled=true&width=256&height=256&srs=EPSG:3857&bbox=11892990.104947144,-724011.5319171896,11893601.601173425,-723400.0356909074
```

Auth: none

GeoServer WMS proxy via GeoWebCache — no auth. Single URL for GetMap, GetFeatureInfo and GetLegendGraphic; whatever your map client appends is forwarded as-is.

This endpoint requires:

- `version=1.1.1`
- `srs`
- `tiled=true`
- a bbox aligned to the tile grid for that srs/zoom level

#### Operations

- **GetMap** (shown in this example): `layers`, `bbox`, `width`, `height`, `format`, `srs`, `version`, `tiled`
- **GetFeatureInfo**: same as GetMap plus `query_layers`, `info_format`, and click point `i`/`j`
- **GetLegendGraphic**: `layer` and `format` only

`layers` must be `workspace:layer_name` — see the sibling **Workspaces & Layers** request for allowed values.

#### Integration

Don't hand-build `bbox`/`width`/`height` yourself. Point a WMS tile layer (e.g. Leaflet's `L.tileLayer.wms`) at this URL and let it compute those per pan/zoom — see the Developer Integration note on this folder for an example.

#### Errors

A `404` can mean an unknown layer name **or** a misaligned bbox/grid request — it does not by itself confirm the layer name is wrong.

#### Response

Raw image bytes. `GetMap`/`GetLegendGraphic` responses are cached (`Cache-Control: public, max-age=3600`); `GetFeatureInfo` is not.

### Workspaces & Layers

```
GET {{url}}/api/public/geohazard/map-layer/layers
```

Auth: none

No auth. Lists the GeoServer workspaces this deployment allows, so a client does not have to hardcode them.

GetCapabilities is disabled on the WMS Layer by default. Full layer names are provided directly to the requesting institution through a separate official channel upon request.

##### Response

| Key | Overview | Value |
|---|---|---|
| data.workspaces | Allowed GeoServer workspaces, the part before `:` in a WMS `layers` value | `array` of `string` |
| data.layers | Always an empty list on this public endpoint — layer names come through the official channel above | `array` |

**Example: Response - List Workspaces & Layers** (200 OK)

```json
{
  "success": true,
  "data": {
    "workspaces": [
      "pmbgi",
      "stakeholder_pvmbg"
    ],
    "layers": []
  }
}
```

## Common Alerting Protocol (CAP)

Contains: **VONA by Notice Number**, **VONA by Volcano**, **VEN by UUID**, **Feed**

XML-formatted alerts in the [Common Alerting Protocol (CAP)](https://docs.oasis-open.org/emergency/cap/v1.2/CAP-v1.2-os.html) v1.2 standard — an [OASIS](https://docs.oasis-open.org/emergency/cap/v1.2/CAP-v1.2-os.html)-developed, [ITU](https://www.itu.int/en/ITU-D/Emergency-Telecommunications/Pages/Common-Alerting-Protocol-and-Call-to-Action.aspx)-adopted format that lets a single emergency alert broadcast across multiple communication networks simultaneously, suited to standard CAP consumer systems such as aviation warning systems. **Feed** (Atom XML) is the entry point: it lists the latest VONAs and VENs along with the Notice Number / UUID needed to fetch a single one via the other three endpoints. Content is real-time and requires no authentication.

### VONA by Notice Number

```
GET {{url}}/api/public/cap/vona/:noticeNumber
```

Auth: none

Shows VONA information by Notice Number, in Common Alerting Protocol (CAP) v1.2 XML format. Notice Number can be obtained from Feed.

Response: XML (`application/xml`), not JSON — suited to standard CAP consumer systems (e.g. aviation warning systems). Immutable per notice, publicly cached for 6 hours.

**Example: Response - VONA by Notice Number** (200 OK)

```xml
<?xml version="1.0" encoding="UTF-8"?>
<alert xmlns="urn:oasis:names:tc:emergency:cap:1.2">
  <identifier>2026SMR1417</identifier>
  <sender>magma.esdm.go.id</sender>
  <sent>2026-07-15T08:40:03+07:00</sent>
  <status>Actual</status>
  <msgType>Alert</msgType>
  <scope>Public</scope>
  <info>
    <language>en-US</language>
    <category>Geo</category>
    <event>Volcanic Ash</event>
    <urgency>Expected</urgency>
    <severity>Severe</severity>
    <certainty>Observed</certainty>
    <effective>2026-07-15T08:40:03+07:00</effective>
    <expires>2026-07-15T14:40:03+07:00</expires>
    <senderName>PVMBG / MAGMA Indonesia</senderName>
    <headline>Semeru — Volcanic Ash — ORANGE</headline>
    <description>Eruption with volcanic ash cloud at 0140 UTC (0840 local). Best estimate of ash-cloud top is around 13363 FT (4176 M) above sea level or 1600 FT (500 M) above summit. May be higher than what can be observed clearly. Source of height data: ground observer. Ash cloud moving from northeast to east.</description>
    <web>https://magma.esdm.go.id/volcano/vona/issued/2026SMR1417/detail</web>
    <parameter>
      <valueName>notice_number</valueName>
      <value>2026SMR1417</value>
    </parameter>
    <parameter>
      <valueName>aviation_color_code</valueName>
      <value>ORANGE</value>
    </parameter>
    <parameter>
      <valueName>previous_color_code</valueName>
      <value>ORANGE</value>
    </parameter>
    <parameter>
      <valueName>ash_height_m</valueName>
      <value>500</value>
    </parameter>
    <parameter>
      <valueName>ash_color</valueName>
      <value>Putih</value>
    </parameter>
    <parameter>
      <valueName>ash_direction</valueName>
      <value>Timur Laut, Timur</value>
    </parameter>
    <parameter>
      <valueName>ash_intensity</valueName>
      <value>Tebal</value>
    </parameter>
    <parameter>
      <valueName>amplitude_mm</valueName>
      <value>22.0</value>
    </parameter>
    <parameter>
      <valueName>duration_s</valueName>
      <value>107.0</value>
    </parameter>
    <area>
      <areaDesc>Semeru (Lumajang, Malang, Jawa Timur)</areaDesc>
      <circle>-8.108000,112.920000 10</circle>
      <geocode>
        <valueName>smithsonian</valueName>
        <value>263300</value>
      </geocode>
    </area>
  </info>
</alert>

```

### VONA by Volcano

```
GET {{url}}/api/public/cap/vona/latest/:smithsonianId
```

Auth: none

Shows the latest VONA for a single volcano, in CAP v1.2 XML format. The path parameter is the Smithsonian ID (not the PVMBG volcano code) — available from [https://volcano.si.edu/](https://volcano.si.edu/) or from the `smithsonian_id` field on Daftar VONA / Daftar Gunung Api Aktif.

Response: XML. Since "latest" changes over time, publicly cached for only 30 seconds.

**Example: Response - VONA by Volcano** (200 OK)

```xml
<?xml version="1.0" encoding="UTF-8"?>
<alert xmlns="urn:oasis:names:tc:emergency:cap:1.2">
  <identifier>2026AGU032</identifier>
  <sender>magma.esdm.go.id</sender>
  <sent>2026-12-01T07:39:00+08:00</sent>
  <status>Actual</status>
  <msgType>Alert</msgType>
  <scope>Public</scope>
  <info>
    <language>en-US</language>
    <category>Geo</category>
    <event>Volcanic Ash</event>
    <urgency>Expected</urgency>
    <severity>Minor</severity>
    <certainty>Unknown</certainty>
    <effective>2026-12-01T07:39:00+08:00</effective>
    <expires>2026-12-01T13:39:00+08:00</expires>
    <senderName>PVMBG / MAGMA Indonesia</senderName>
    <headline>Agung — Volcanic Ash — GREEN</headline>
    <description>Ash-cloud is not observed. Ash-cloud is not observed. </description>
    <web>https://magma.esdm.go.id/volcano/vona/issued/2026AGU032/detail</web>
    <parameter>
      <valueName>notice_number</valueName>
      <value>2026AGU032</value>
    </parameter>
    <parameter>
      <valueName>aviation_color_code</valueName>
      <value>GREEN</value>
    </parameter>
    <parameter>
      <valueName>previous_color_code</valueName>
      <value>GREEN</value>
    </parameter>
    <parameter>
      <valueName>ash_height_m</valueName>
      <value>0</value>
    </parameter>
    <parameter>
      <valueName>amplitude_mm</valueName>
      <value>0.0</value>
    </parameter>
    <parameter>
      <valueName>duration_s</valueName>
      <value>0.0</value>
    </parameter>
    <area>
      <areaDesc>Agung (Karangasem, Bali)</areaDesc>
      <circle>-8.342000,115.508000 10</circle>
      <geocode>
        <valueName>smithsonian</valueName>
        <value>264020</value>
      </geocode>
    </area>
  </info>
</alert>

```

### VEN by UUID

```
GET {{url}}/api/public/cap/ven/:uuid
```

Auth: none

Shows a single eruption event (VEN), in CAP v1.2 XML format. UUID can be obtained from Feed or from the `id` field on Daftar Kejadian Letusan.

Response: XML. Immutable per notice, publicly cached for 6 hours.

**Example: Response - VEN by UUID** (200 OK)

```xml
<?xml version="1.0" encoding="UTF-8"?>
<alert xmlns="urn:oasis:names:tc:emergency:cap:1.2">
  <identifier>674a33b1-f192-46cf-b477-3c91eeed1d74</identifier>
  <sender>magma.esdm.go.id</sender>
  <sent>2026-07-15T13:32:00+09:00</sent>
  <status>Actual</status>
  <msgType>Alert</msgType>
  <scope>Public</scope>
  <info>
    <language>id-ID</language>
    <category>Geo</category>
    <event>Volcanic Eruption</event>
    <urgency>Expected</urgency>
    <severity>Severe</severity>
    <certainty>Observed</certainty>
    <effective>2026-07-15T13:32:00+09:00</effective>
    <expires>2026-07-15T19:32:00+09:00</expires>
    <senderName>PVMBG / MAGMA Indonesia</senderName>
    <headline>Ibu — Volcanic Eruption — Level II (Waspada)</headline>
    <description>Erupsi ini terekam di seismograf dengan amplitudo maksimum 28.0 mm dan durasi 41.0 detik.</description>
    <instruction>1. Masyarakat di sekitar G. Ibu dan pengunjung/wisatawan agar tidak beraktivitas di dalam radius 2 km dan perluasan sektoral berjarak 3.5 km ke arah bukaan kawah di bagian utara dari kawah aktif G. Ibu.
2. Jika terjadi hujan abu, masyarakat yang beraktivitas di luar rumah disarankan untuk menggunakan pelindung hidung, mulut (masker) dan mata (kacamata).
3. Seluruh pihak agar menjaga kondusivitas suasana di masyarakat, tidak menyebarkan narasi bohong (hoax), dan tidak terpancing isu-isu yang tidak jelas sumbernya. Masyarakat agar selalu mengikuti arahan dari Pemerintah Daerah.
4. Pemerintah Kabupaten Halmahera Barat agar senantiasa berkoordinasi dengan Pusat Vulkanologi dan Mitigasi Bencana Geologi di Bandung atau dengan Pos Pengamatan G. Ibu di Gam Ici untuk mendapatkan informasi langsung tentang aktivitas G. Ibu.
5. Masyarakat, instansi pemerintah, maupun instansi terkait lainnya dapat memantau perkembangan aktivitas maupun rekomendasi G. Ibu melalui aplikasi android Magma Indonesia, website Magma Indonesia (www.vsi.esdm.go.id atau https://magma.esdm.go.id), dan media sosial PVMBG (facebook, twitter, dan instagram).</instruction>
    <web>https://magma.esdm.go.id/volcano/eruption-notice/674a33b1-f192-46cf-b477-3c91eeed1d74/detail</web>
    <parameter>
      <valueName>alert_level</valueName>
      <value>Level II (Waspada)</value>
    </parameter>
    <parameter>
      <valueName>ash_height_m</valueName>
      <value>0</value>
    </parameter>
    <parameter>
      <valueName>amplitude_mm</valueName>
      <value>28.0</value>
    </parameter>
    <parameter>
      <valueName>duration_s</valueName>
      <value>41.0</value>
    </parameter>
    <area>
      <areaDesc>Ibu (Halmahera Barat, Maluku Utara)</areaDesc>
      <polygon>1.476981759000068,127.63471560400001 1.47783131500006,127.6280333850001 1.481848251000031,127.62128423900003 1.487332091000042,127.6173252640001 1.493897553000068,127.61565019500006 1.501691637000022,127.61687675600001 1.507414881000045,127.62048573100003 1.511399168000025,127.62593478700012 1.513084908000053,127.63245861300004 1.512235339000028,127.63914093700009 1.508969782000065,127.64504322700009 1.503746885000055,127.64933651100012 1.496168971000031,127.65152405800006 1.489443996000034,127.65067983900008 1.48350403400002,127.64743501500004 1.479183325000065,127.6422453240001 1.476981759000068,127.63471560400001</polygon>
      <polygon>1.518147713000076,127.64236883400008 1.503064309000024,127.6435823600001 1.495021731000065,127.64724673 1.490572139000051,127.64665186400009 1.486479466000048,127.64458173300011 1.481887107000034,127.63875205400007 1.481577777000041,127.63018599400004 1.48324339900006,127.62635506200002 1.48869236500002,127.62109645300006 1.500185162000037,127.61481467600004 1.504158862000054,127.61529056800009 1.506086225000047,127.62321417300006 1.515389918000039,127.6272592570001 1.518618846000038,127.63042394000001 1.517676580000057,127.63707215400007 1.519446899000059,127.64101254200011 1.518147713000076,127.64236883400008</polygon>
      <geocode>
        <valueName>smithsonian</valueName>
        <value>268030</val
... [52 chars trimmed]
```

### Feed

```
GET {{url}}/api/public/cap/feed
```

Auth: none

Shows the curated Atom feed of the latest VONAs and VENs, in CAP v1.2 format — the entry point for finding the Notice Number (VONA) and UUID (VEN) used by the other CAP endpoints.

Response: Atom XML (`application/atom+xml`). Content changes as new notices are published, publicly cached for 30 seconds.

**Example: Response - Feed** (200 OK)

```xml
<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom">
    <id>urn:magma:cap:feed</id>
    <title>MAGMA Indonesia — Volcano Alerts (CAP)</title>
    <updated>2026-07-15T13:14:41+07:00</updated>
    <entry>
        <id>urn:magma:ven:674a33b1-f192-46cf-b477-3c91eeed1d74</id>
        <title>Ibu — Volcanic Eruption — Level II (Waspada)</title>
        <updated>2026-07-15T13:32:00+09:00</updated>
        <link rel="alternate" type="application/xml" href="https://vsi.esdm.go.id/data/api/public/cap/ven/674a33b1-f192-46cf-b477-3c91eeed1d74"/>
        <summary>Erupsi ini terekam di seismograf dengan amplitudo maksimum 28.0 mm dan durasi 41.0 detik.</summary>
    </entry>
    <entry>
        <id>urn:magma:ven:81aaea0a-6787-4131-b9e0-d2de8e9ef080</id>
        <title>Lewotobi Laki-laki — Volcanic Eruption — Level III (Siaga)</title>
        <updated>2026-07-15T13:25:00+08:00</updated>
        <link rel="alternate" type="application/xml" href="https://vsi.esdm.go.id/data/api/public/cap/ven/81aaea0a-6787-4131-b9e0-d2de8e9ef080"/>
        <summary>Erupsi ini terekam di seismograf dengan amplitudo maksimum 22.2 mm dan durasi 102.0 detik.</summary>
    </entry>
    <entry>
        <id>urn:magma:ven:6c768294-656d-458e-bc48-ddc939c11da1</id>
        <title>Lewotobi Laki-laki — Volcanic Eruption — Level III (Siaga)</title>
        <updated>2026-07-15T11:32:00+08:00</updated>
        <link rel="alternate" type="application/xml" href="https://vsi.esdm.go.id/data/api/public/cap/ven/6c768294-656d-458e-bc48-ddc939c11da1"/>
        <summary>Erupsi ini terekam di seismograf dengan amplitudo maksimum 14.8 mm dan durasi 177.0 detik.</summary>
    </entry>
    <entry>
        <id>urn:magma:ven:136c3ec0-42a1-4fa9-a9f9-95e8b8f16479</id>
        <title>Semeru — Volcanic Eruption — Level III (Siaga)</title>
        <updated>2026-07-15T11:20:00+07:00</updated>
        <link rel="alternate" type="application/xml" href="https://vsi.esdm.go.id/data/api/public/cap/ven/136c3ec0-42a1-4fa9-a9f9-95e8b8f16479"/>
        <summary>Erupsi disertai Awan Panas Guguran jarak luncur tidak diketahui  visual gunung tertutup kabut  Erupsi ini terekam di seismograf dengan amplitudo maksimum 22.0 mm dan durasi 187.0 detik.</summary>
    </entry>
    <entry>
        <id>urn:magma:vona:2026SMR1417</id>
        <title>Semeru — Volcanic Ash — ORANGE</title>
        <updated>2026-07-15T08:40:03+07:00</updated>
        <link rel="alternate" type="application/xml" href="https://vsi.esdm.go.id/data/api/public/cap/vona/2026SMR1417"/>
        <summary>Eruption with volcanic ash cloud at 0140 UTC (0840 local). Best estimate of ash-cloud top is around 13363 FT (4176 M) above sea level or 1600 FT (500 M) above summit. May be higher than what can be observed clearly. Source of height data: ground observer. Ash cloud moving from northeast to east.</summary>
    </entry>
    <entry>
        <id>urn:magma:ven:8df8a206-668f-466b-98b9-6ef1eee75926</id>
        <title>Semeru — Volcanic Eruption — Level III (Siaga)</title>
        <updated>2026-07-15T08:40:00+07:00</updated>
        <link rel="alternate" type="application/xml" href="https://vsi.esdm.go.id/data/api/public/cap/ven/8df8a206-668f-466b-98b9-6ef1eee75926"/>
        <summary>Erupsi ini terekam di seismograf dengan amplitudo maksimum 22.0 mm dan durasi 107.0 detik.</summary>
    </entry>
    <entry>
        <id>urn:magma:ven:d0a89f95-a550-4b14-b9f8-bd9094182b4e</id>
        <title>Lewotobi Laki-laki — Volcanic Eruption — Level III (Siaga)</title>
        <updated>2026-07-15T08:16:00+08:00</updated>
        <link rel="alternate" type="application/xml" href="https://vsi.esdm.go.id/data/api/public/cap/ven/d0a89f95-a550-4b14-b9f8-bd9094182b4e"/>
        <summary>Erupsi ini terekam di seismograf dengan amplitudo maksimum 22.2 mm dan durasi 179.0 detik.</summary>
    </entry>
    <entry>
        <id>urn:magma:vona:2026DUK030</id>
        <title>Dukono — Volcanic Ash — ORANGE</title>
        <updated>2026-07-15T07:02:51+09:
... [23388 chars trimmed]
```
