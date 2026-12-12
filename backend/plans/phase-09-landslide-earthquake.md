# Phase 9: F1 Watcher (landslide, earthquake), F7 Simulation for both

> **Status:** Done, 2026-12-12 (live manual check pending: MAGMA unreachable)
> **Features:** F1, F3, F7 (landslide and earthquake)
> **References:** docs/backend-phases.md Phase 9; docs/backend_architecture.md §2 (5–7), §5, §6

## Context
Volcano alerts run end to end. Landslide reports (tanggapan gerakan tanah) and earthquake studies (kajian gempa) are PVMBG follow-ups: they come after the event, carry a recommendation, and have no level or next-update time. They go through the same pipeline: event → draft → approve → send → receipts.

## Scope
| Module | Work |
|---|---|
| `hazards/ground_movement.py` | `ground-movement/filter?province_id&city_id&start_date` (no `end_date`: MAGMA rejects today); full text from `ground-movement/:id` (`rekomendasi` is a list of HTML paragraphs). No recommendation → no event (pending). |
| `hazards/earthquake.py` | `earthquake-tsunami/filter?start_date`; the list items are complete. Distance from the epicentre to each active village (haversine); kept when the nearest is within `eq_radius_km`. HTML → text. `berpotensi_tsunami` → BMKG note. |
| `hazards/registry.py` | One `replay(kind, code, source_id)` over the three adapters, for simulation and rebuild. |
| `watcher/` | `poll_highlights` (5 min, `home/esdm`; a change runs the matching sweep now), `sweep_ground_movement`, `sweep_earthquakes` (30 min), `recheck_pending` (15 min: landslides without a recommendation; volcano drafts whose VAR was outdated get a "laporan baru" note). First run of each sweep seeds a baseline, as for VENs. |
| `simulation/` | Candidates for `hazard=ground_movement` (area's regency, or all Indonesia with `scope=all`) and `hazard=earthquake` (with distance to the nearest village). Replay by `source_id`. |
| `drafting/` | Templates `ground_movement_landslide`, `earthquake`; `facts` lines (location, magnitude, depth, distance); per-village `zone_line` for the hazard; outputs (WhatsApp, social, loudspeaker, print) branch on hazard. Follow-ups: no next-update time (the line says "mengikuti laporan berikutnya"). |
| `localise.snapshot` | Adds lat/lng so a draft can show each village's distance from the epicentre. |
| frontend | Simulasi: landslide and earthquake lists; draft village line uses `zone_line`. |

## Design notes
- Dedupe keys: `gm:<id>`, `eq:<id>`. Every landslide/earthquake event opens its own draft (no subject code, nothing to attach to).
- `kind = follow_up`; `level = None`, so no level tasks or KRB responses.
- Earthquakes outside the radius are recorded in the baseline and ignored. With no active village, the sweep notes it and creates nothing.
- Pending landslides are kept 14 days, then dropped (noted on health).
- Workflow `rebuild` uses the registry, so it works for all hazards.

## Tests
Parsing against the fixtures (landslide detail list recommendation, earthquake HTML); a null recommendation creates no draft until the recheck finds it; earthquakes outside the radius are ignored; highlights change triggers a sweep; first run seeds; simulation candidates and replay for both; templates and outputs render for both with C4 parts.

## Manual check
On a scratch DB copy with the stored token (no new MAGMA login), backend on :8018:
1. `GET /api/simulation/candidates?hazard=ground_movement&scope=all` → recent landslide reports.
2. `POST /api/simulation {"kind":"landslide","source_id":"<id>"}` → 201 with a draft; the draft body has the PVMBG recommendation, villages with their ground-movement zone.
3. `GET /api/simulation/candidates?hazard=earthquake` → recent studies with `distance_km`.
4. `POST /api/simulation {"kind":"earthquake","source_id":"<id>"}` → draft with magnitude, depth, distance per village.
5. Run the four jobs once; `/api/health` shows them; budget used stays small.

## Exit
A replayed landslide and earthquake each produce a correct draft; daily budget in `/api/health` stays near the §5 estimate.

## Deviations
- Verification (F2) for follow-ups returns empty camera, seismograph and press sections without an error (`hazard` added to the response); the console shows only the MAGMA report link for them.
- `recheck_pending` doesn't rewrite volcano drafts whose VAR was outdated: it sets the "laporan VAR baru tersedia" note once, and the operator chooses Bangun ulang (rebuild). Only real (not simulated), unsent drafts are checked.
- Earthquake studies with no recommendation also wait in a pending list (`eq-pending`), like landslides.
- `to_plain_text` drops the numbers of HTML `<ol>` items (pre-existing; the wording is kept). Carried forward.

## Result
- Tests: 222 passed (203 + 19 in `tests/test_followups.py`). Frontend typecheck, lint and build pass.
- Live manual check: **not run**. On 2026-12-12 vsi.esdm.go.id and magma.esdm.go.id did not resolve in DNS (other sites did), so every MAGMA call timed out (503 from our API, as designed). The check script is ready: start a backend on :8018 with a scratch DB copy and run the steps above, or use Simulasi → Gerakan tanah / Gempa bumi in the console.
- Unverified against live MAGMA: whether `ground-movement/filter` accepts the area's `province_id`/`city_id` as given by `area/provinces`; whether the filters accept `start_date` without `end_date` (true for the volcano filters).
- Budget: about 288 (highlights) + 96–192 (sweeps) + detail calls a day, within the §5 estimate.
- Carried forward: the live check; ordered-list numbers in plain text.
