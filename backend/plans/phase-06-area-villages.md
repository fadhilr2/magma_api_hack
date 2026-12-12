# Phase 6: B5 Area setup, F4 Village localisation

> **Status:** Done, 2026-12-12
> **Features:** B5, F4.
> **References:** `docs/backend-phases.md` Phase 6; `docs/backend_architecture.md` §4 (cache), §6 (`area_config`, `village`), §9 (per-village section), §12 (routes).

## Context

Until now the watched volcanoes came from `WATCH_VOLCANO_CODES` in `.env`, and a draft said nothing about specific villages. In this phase the operator sets the regency, volcano(es) and village posts once. Each village's hazard zones come from MAGMA's public `my-location` lookup, and every draft gets a section per village. The section shows the zones that apply and the response expected for the village's KRB zone.

## Scope

| Module | Work |
|---|---|
| `models.py` | `area_config` (one row), `village`. |
| `localise/area.py` | Area save, checked against `area/*` and `volcano/list` (24 h cache); watched codes. |
| `localise/service.py` | `my-location` lookup and parsing; village create, update, deactivate, refresh; snapshot for drafts. |
| `api/routes_config.py` | `GET/PUT /api/config/area`; `GET /api/ref/provinces`, `/provinces/{id}/cities`, `/volcanoes`. |
| `api/routes_villages.py` | `GET/POST /api/villages`, `PUT/DELETE /api/villages/{id}`, `POST /api/villages/{id}/refresh-zones`. |
| `watcher/jobs.py` | Codes read from the area setup on every run. |
| `drafting/` | Per-village sections (`builder.village_section`, `_villages.txt.j2`), per-KRB response (`response_by_zone.yaml` `by_krb`). |
| `workflow/service.py` | Rebuild takes a fresh village snapshot; edits may only name villages in the draft. |

## Design

**Area setup.** One row. `PUT` checks the province, the regency (it must belong to that province) and every volcano code against MAGMA's lists, then stores the names next to the IDs. Codes are upper-cased and de-duplicated. Until the area is first saved, `GET` and the watcher use `WATCH_VOLCANO_CODES`. The area's `pusdalops_contact` fills the contact line of each new draft.

**Watcher.** `Watcher.codes` reads the area on every run, so a change applies at the next poll. With `WATCHER_ENABLED=true` the jobs always start. A run with no codes records "no volcano codes configured" and makes no MAGMA call.

**Villages.** Coordinates must lie in my-location's range (lat −11.5 to 6.5, lng 94.5 to 141.5); anything else gets 422. Zones are looked up when a village is created and again when it moves. If MAGMA fails, the village is still saved with `zones_error`, and `refresh-zones` retries (skipping the 30-day cache). A warning, never an error, is returned when my-location places the point outside the configured regency. MAGMA writes a regency as `MAGELANG` and a city as `KOTA MAGELANG`, so a city never matches the regency of the same name. Delete only deactivates a village: Phase 7 receipts will point at it.

**Zones.** `parse_zones` keeps only what a draft shows:

| Field | From my-location |
|---|---|
| `krb` | `volcano` when `indga` is 1–3: volcano name, level, remark |
| `volcano_advisory` | `volcano_advisory`: name and remark only, **never a level** |
| `ground_movement` | `unsur`, `keterangan` |
| `earthquake` | `kelas`, `namobj` |
| `tsunami` | `unsur`, `wilayah`, `tahun` |

**Draft sections.** When a draft is created or rebuilt, the active villages are snapshotted into `locked.villages`. Zones are PVMBG data, so they are locked (C3), and approval freezes them with the message. A village's KRB counts only when it belongs to this draft's volcano; otherwise the section says "Di luar KRB G. …" and names the other volcano's KRB. New drafts select every village. The operator can deselect villages and add a note per village (`selected_village_ids`, `village_notes`); naming a village that isn't in the draft gets 422. Rebuild keeps the operator's selection and selects villages added since.

**Response per zone.** `response_by_zone.yaml` gains `by_krb`, the sentence of Andreastuti Table 1 that names each zone. On load, each one is checked to be part of the level's full text, so nothing is reworded. The message carries our Indonesian translation, labelled `message_label`; `locked.villages[].response.original` keeps the English.

Example (live data, Merapi, Level III):

```
Desa/kelurahan (3):
- Desa Atas, Kec. Dukun (kontak: Kasi Trantib)
  KRB III G. Merapi: sering terlanda aliran awan panas, aliran lava, guguran batu pijar, gas beracun, dan lontaran batu pijar
  Respons yang diharapkan: Masyarakat di KRB III menghentikan aktivitas sehari-hari dan bersiap mengungsi.
  Gerakan tanah: Menengah | Gempa bumi: Kawasan Rawan Bencana Gempabumi Rendah | Tsunami: -
- Desa Bawah, Kec. Muntilan (kontak: Kasi Trantib)
  Di luar KRB G. Merapi
  Gerakan tanah: Rendah | Gempa bumi: Kawasan Rawan Bencana Gempabumi Menengah | Tsunami: -
(Respons yang diharapkan: terjemahan tim dari Andreastuti et al. (2023), Tabel 1 (HZ = Kawasan Rawan Bencana/KRB).)
```

An advisory appears as `Pemodelan, bukan KRB (<name>): <remark>`. A village without zones shows "Zona belum tersedia".

## Tests

`tests/test_localise.py` (30):

- my-location fixture parsing; map-layer IDs dropped.
- An advisory is never a KRB level (nor is `indga` 0), and its section shows no KRB label.
- Volcano name matching; regency vs city comparison.
- Coordinates outside Indonesia get 422; regency mismatch gives a warning; a MAGMA failure saves the village and refresh fills its zones; moving a village fetches its zones again; delete deactivates.
- The coordinator can read but can't change villages or the area (403).
- Area: env fallback until saved; unknown province, regency or volcano gets 422; reference lists; the watcher follows the area and makes no call with no codes.
- Drafts: one section per village with the right per-zone response; another volcano's KRB; deselect and notes (unknown village gets 422); the approved message keeps its sections after villages change; rebuild keeps the selection and adds new villages; a pre-Phase 6 draft still renders.

## Manual check

In `/docs`, logged in as `operator` (see `how-to-run.md`). Every PUT/POST/DELETE needs `XMLHttpRequest` in `x-requested-with`.

1. `GET /api/ref/provinces` → find `JAWA TENGAH` (`"33"`). `GET /api/ref/provinces/{province_id}/cities` with `33` → `KABUPATEN MAGELANG` (`"3308"`). `GET /api/ref/volcanoes` → `MER` is Merapi.
2. `PUT /api/config/area`:
   ```json
   {"province_id": "33", "city_id": "3308", "volcano_codes": ["MER"], "pusdalops_contact": "Pusdalops BPBD Kab. Magelang"}
   ```
   Expect `"configured": true`, `"city_name": "KABUPATEN MAGELANG"`. `GET /api/health` → `watcher.watched_codes` is `["MER"]`.
3. `POST /api/villages` three times:
   ```json
   {"name": "Desa Atas", "kecamatan": "Dukun", "lat": -7.56, "lng": 110.41, "contact_label": "Kasi Trantib"}
   {"name": "Desa Tengah", "kecamatan": "Dukun", "lat": -7.59, "lng": 110.35, "contact_label": "Kasi Trantib"}
   {"name": "Desa Bawah", "kecamatan": "Muntilan", "lat": -7.61, "lng": 110.32, "contact_label": "Kasi Trantib"}
   ```
   Expect `zones.krb.level` 3, 2 and `null`, and `warnings` `[]`.
4. `POST /api/villages` with `{"name": "Luar", "lat": 20, "lng": 110}` → 422. With `{"name": "Kel. Kota", "lat": -7.48, "lng": 110.22}` → 201 with the warning "Koordinat berada di KOTA MAGELANG, bukan KABUPATEN MAGELANG."; then `DELETE /api/villages/{id}` for it → `"active": false`.
5. `POST /api/simulation` with `{"kind": "level_change", "code": "MER"}` → `GET /api/drafts/{draft_id}`: `body` has "Desa/kelurahan (3):" with the KRB III, KRB II and outside sections as in the example above, and "Kontak Pusdalops: Pusdalops BPBD Kab. Magelang".
6. `PATCH /api/drafts/{id}` with `{"version": <version>, "editable": {"selected_village_ids": [<Desa Atas id>]}}` → the body shows "Desa/kelurahan (1):".

## Exit

Three test villages saved, each with zones; a draft shows one section per village.

## Deviations

- The area row is not seeded from `WATCH_VOLCANO_CODES` on start. Until it is saved, `GET /api/config/area` and the watcher fall back to the env value (`configured: false`). Same effect, with no write at start-up.
- Area logic lives in `localise/area.py` rather than in the route module.
- Added: the area's `pusdalops_contact` fills new drafts; the message has its own translation label (`message_label`), because the existing label says the English original is included, which holds only for the operator's material.
- Added: `village_notes` and `selected_village_ids` are checked against the draft's villages (422).

## Result

- `uv run pytest`: **160 passed** (30 new in `tests/test_localise.py`).
- Live check on a copy of the dev database, in-process (no new MAGMA login; 3 budget calls): steps 2–5 above gave the zones and the draft shown in the example; the 4 existing drafts still render.
- Manual check in `/docs`: steps 1–5 passed. Step 6 (deselect) was run in-process on the database copy: PATCH with only Desa Atas gave "Desa/kelurahan (1):".
