# Phase 4: F3 Draft generator

> **Status:** Done, 2026-12-12 (reference check against the PDFs carried forward)
> **Features:** F3 (volcano part); C3 and C4 (drafts part).
> **References:** `docs/backend-phases.md` Phase 4; `docs/backend_architecture.md` §5 (eruption bursts, VAR lag), §7, §8.

## Context

Phase 2 turns MAGMA volcano changes into `event` rows. This phase turns every event into a draft in the BPBD format automatically. Each draft has two parts:
- **Locked fields** from PVMBG: level label, the recommendation word for word, source, MAGMA link, times, disclaimer, next update, and SIMULASI when simulated.
- **Editable fields** for the operator.

The draft also carries the operator's level checklist, the expected community response per hazard zone, and a glossary. All three are copied from cited sources, never written by us. Phase 5 adds editing and the approval workflow.

## Scope

| Module | Work |
|---|---|
| `drafting/reference/*.yaml`, `drafting/reference.py` | Level tasks, response by zone, glossary; loaded and validated once. |
| `drafting/builder.py` | `locked_json` and `editable_json` from an event; `render_body`. |
| `drafting/templates/*.txt.j2` | Message text: `_base` (always-present parts), level change, eruption. |
| `drafting/service.py` | `on_event`: open a draft, or attach a VEN to the volcano's open draft. |
| `watcher/`, `simulation/` | Call `on_event` after each stored event. |
| `api/routes_drafts.py` | Read-only `GET /api/drafts`, `GET /api/drafts/{id}` (any role). |
| `models.py` | `draft`, `draft_event`. |

## Reference sources

The tables are transcribed from the Markdown copies in `lomba/magma_api_hack/idea/references/`. Every entry records its `source` and `transcribed_from`, plus `checked: false` until someone checks it against the PDF.

| File | Source |
|---|---|
| `level_tasks.yaml` | BPBD Provinsi Bali (2023), *Buku Panduan Personil UPTD PBD*, Edisi Kedua, **Tabel 5.6** (§5.5.4). Indonesian, word for word. |
| `response_by_zone.yaml` | Andreastuti et al. (2023), J. Appl. Volcanol. 12:3, **Table 1**: community response per level for HZ I/II/III. The English original is word for word; the Indonesian next to it is **our translation**, always labelled as such. Also BNPB (2012), *Pedoman Sistem Peringatan Dini Berbasis Masyarakat*, **Tabel 4.1**, Indonesian, word for word. |
| `glossary.yaml` | Bali handbook **Tabel 5.3** (level "Penjelasan"), **Tabel 5.4** (KRB I–III), **Daftar Istilah Kunci**. Only terms the sources define. |

Andreastuti's "Frequency of Report" column is not used. The next update follows MAGMA's report cadence (`description.md` §5): 24 h at Level I–II, 6 h at Level III–IV.

## Design

- **`locked_json`**, built from the stored event payload with no MAGMA calls:
  - The event, as PVMBG published it: hazard, subtype, title, volcano, level and `level_label`, the recommendation word for word plus the report it came from, description, event time.
  - Attribution: source "MAGMA Indonesia, PVMBG", MAGMA link, disclaimer.
  - Times: issue time and next update, both in the volcano's own time zone.
  - Flags and notes: simulated flag; VAR notes (`var_outdated`, `var_missing`); attached eruptions.
  - Reference material: level tasks, response by zone, glossary.
  - `press_releases: []`, filled in Phase 8.
- **`editable_json`**: `pusdalops_contact`, `notes`, `village_notes`, `selected_village_ids`. All empty until Phase 5 (editing) and Phase 6 (area and villages).
- **Message body** rendered from Jinja2 plain-text templates, autoescape off. `_base.txt.j2` always adds:
  - the SIMULASI banner, when simulated;
  - source with its link, issue time, next update;
  - disclaimer, Pusdalops contact;
  - the glossary, in its own "Keterangan istilah" block, never mixed into the recommendation.

  The level tasks and the response by zone are operator material: they are in `locked_json`, not in the message.
- **Eruption bursts**: a VEN for a volcano that already has an open draft (status not `sent`) with the same `simulated` flag attaches to it. It adds a `draft_event` row and an `attached_eruptions` entry, and bumps `version`. A level change always opens a new draft.
- **Failure isolation**: if drafting fails in the watcher, the event is kept and the error is logged and recorded in the job state.

## Tests

`tests/test_drafting.py`:
- **Recommendation**: the recommendation in `locked_json` and in the body equals `to_plain_text` of the raw MAGMA text, for both a VAR and a VEN.
- **Always present**: "MAGMA Indonesia, PVMBG", the disclaimer and the issue time are in every body. "SIMULASI" appears only when simulated.
- **Next update**: Level III gives +6 h and Level II +24 h. An unknown level gives none.
- **Reference data**: level tasks match the YAML, every entry has a source, and the glossary lists only terms that appear in the text.
- **VAR-lag note**: shown when `var_outdated` is set.
- **Attaching**:
  - A VEN burst gives one draft with two events, version 2.
  - Simulated and real events never mix.
  - A `sent` draft isn't reused.
  - A level change opens its own draft.
- **Watcher and API**: the watcher creates drafts, and a drafting failure keeps the event. Simulate, then the draft appears in `GET /api/drafts` and its detail has a body.

## Manual check

In `/docs`, with `XMLHttpRequest` in the `x-requested-with` field of every POST.

1. `POST /api/auth/login`:
   ```json
   {"username": "operator", "password": "<SEED_OPERATOR_PASSWORD>"}
   ```
2. `GET /api/simulation/candidates` with `code` = `KAR`. Copy two `ven_id` values from `"kind": "eruption"` entries.
3. `POST /api/simulation`:
   ```json
   {"kind": "eruption", "code": "KAR", "ven_id": "<first ven_id>"}
   ```
   The response has a `draft_id`. `GET /api/drafts/{id}`: the body shows SIMULASI, the level label and recommendation exactly as on MAGMA, source, issue time, next update (+24 h at Level II), disclaimer and the glossary block.
4. `POST /api/simulation`:
   ```json
   {"kind": "eruption", "code": "KAR", "ven_id": "<second ven_id>"}
   ```
   It attaches to the same draft (same `draft_id`, `version` 2, two `event_ids`, "Laporan erupsi berikutnya (1)" in the body).
5. `POST /api/simulation`:
   ```json
   {"kind": "level_change", "code": "KAR"}
   ```
   This opens a new draft. `locked.level_tasks.items` matches Tabel 5.6 Level II. Replaying another KAR eruption now attaches to this newest open draft.
6. Check the three YAML files in `app/drafting/reference/` against the original PDFs, then set `checked: true` in each.

## Exit

A replayed level change and eruption each produce a complete draft (`docs/backend-phases.md`).

## Deviations

- **Press-release links move to Phase 8**, which adds the `press-release` calls.
- **The exposed area and per-village sections come in Phase 6**, with villages.
- **Andreastuti Table 1 is in English**: the Indonesian shown is our translation, labelled as such, with the original kept next to it.
- **Added BNPB 2012 Tabel 4.1** (level → community response, in Indonesian) alongside Andreastuti's per-zone table.
- **Read-only drafts routes in Phase 4**, for checking drafts in `/docs`. Phase 5 adds PATCH and the transitions.
- **A VEN attaches to the volcano's newest open draft of any type**, including a level-change draft (§5 says "an unsent draft"). The "Laporan erupsi berikutnya" section is therefore in the shared base template, and attaching refreshes the glossary with the attached recommendations. When an attached VEN's recommendation differs from the draft's, it is quoted in full under that VEN.
- **`draft` has extra columns** `subject_code`, `hazard`, `subtype`, `simulated` (besides §7's), to find a volcano's open draft without reading JSON.
- **`POST /api/simulation` returns `draft_id`** with the event.
- **Transcription normalised only the markup**: Markdown bold removed and the LaTeX in Tabel 5.4 written as plain text ("±6 km"); wording unchanged.

## Result

- `uv run pytest`: **112 passed** (26 new in `tests/test_drafting.py`).
- Live check on a copy of the dev database (no new MAGMA login): a KAR level change opened draft 1; two KAR eruptions attached to it (version 3, three events). The body showed SIMULASI, MAGMA's label and recommendation with report number 202612112400, both eruptions in WITA, next update +24 h, source, disclaimer and the Level II glossary entry.
- Manual check in `/docs`: **passed**.
- Carried forward: the user checks the three YAML files against the original PDFs and sets `checked: true`; press-release links (Phase 8); per-village sections and Pusdalops contact from area setup (Phase 6).
