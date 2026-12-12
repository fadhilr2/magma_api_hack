# Phase 8: F2 Verification panel, F5 Channel outputs

> **Status:** Done, 2026-12-12
> **Features:** F2; F5 (outputs part); C3, C4 in every output.
> **References:** `docs/backend-phases.md` Phase 8; `docs/backend_architecture.md` §4, §8–9, §12; BNPB (2012) §3.2.2.

## Context

Until now the operator had to check an event in MAGMA by hand and rewrite the message for each channel. This phase adds:
- a verification panel: live camera and seismograph images, press releases and MAGMA links, in one call;
- four ready-to-post outputs: WhatsApp per village with a share link, a social caption, a loudspeaker script per village and an A4 print page. They are previewed while drafting and frozen at approval.

## Scope

| Module | Work |
|---|---|
| `drafting/verification.py` | `volcano/visual`, `volcano/helicorder` (5 min cache), `press-release` (30 min) for the draft's volcano; each section fails on its own. |
| `drafting/outputs.py`, `templates/outputs/` | `render_outputs`, `with_links`, `wa_url`; templates `whatsapp`, `social`, `loudspeaker` (text), `print` (HTML, autoescaped), shared `_event` and `_footer`. |
| `drafting/builder.py`, `localise/area.py` | `locked.issuer` ("BPBD Kabupaten Magelang") from the area. |
| `workflow/service.py` | Approve freezes `outputs_json.outputs`; rebuild passes the issuer. |
| `api/routes_drafts.py` | `GET /api/drafts/{id}/verification`, `/outputs`, `/print`. |

## Design

**Verification.** Three MAGMA calls, run in parallel, all `priority` and cached:
- `cameras`: `id`, `station`, `sensor`, `captured_at`, `image_url`, `stale` (frame older than 1 h).
- `seismographs`: `scnl`, `station`, `channel`, `image_url` (preview).
- `press_releases`: `title`, `date`, `letter_number`, `url`.

Each section is `{items, error, stale, fetched_at}`. MAGMA's own filter is used (`volcano_code`, `volcode`) and the results are filtered again by code. `reports` lists the MAGMA links of the draft's event and any attached eruptions. The images are MAGMA's public URLs, loaded directly by the browser.

**Outputs.** Built from the same locked and editable parts as the body. PVMBG's level label and recommendation are quoted as stored (C3). Every output ends with a shared footer: source, issue time, update and next update, Pusdalops contact and disclaimer (C4). Each output starts and ends with SIMULASI when simulated.

| Output | Per | Notes |
|---|---|---|
| WhatsApp | village | Event lines, the village's KRB line and response (labelled translation), the village note, then "Pesan lengkap & konfirmasi terima: <link>" and the footer. `wa_url` = `https://wa.me/?text=` + the whole text percent-encoded. |
| Social | draft | Event lines and "Informasi dari <issuer>." No village data, no glossary. |
| Loudspeaker | village | BNPB (2012) §3.2.2 standard text with its slots filled (the template header cites it). The response is the village's per-KRB translation, or outside any KRB, BNPB Table 4.1 `respon_masyarakat` for the level. Then the village note, the PVMBG recommendation and "Tunggu informasi lanjutan dari <issuer> dan PVMBG." |
| Print | draft | A4 (`@page`), issuer header, SIMULASI banner, full body, villages table (name, kecamatan, KRB, contact), footer. Served with a no-script CSP. |

**Links.** Village links exist only after send. Until then, WhatsApp texts carry a placeholder, shown as "(tautan desa dibuat saat pesan dikirim)". After send, `with_links` puts in each village's own `/r/<code>` and recomputes `wa_url`.

**Frozen.** Approve stores `outputs_json.outputs` next to `body` and `village_bodies`; `/outputs` and `/print` read it once approved (`"frozen": true`). Drafts approved before Phase 8 render live, which gives the same text since they can't change.

## Tests

`tests/test_outputs.py` (14) and `tests/test_verification.py` (5):

- Every output (WhatsApp ×2, social, loudspeaker ×2, print) has the source, issue time, next update, disclaimer and SIMULASI; every text output has the recommendation word for word, the level label and the contact.
- WhatsApp: one per village with only its own section. The pending-link note before send; after send, each village's own link and not the other's. `wa_url` round-trips (`unquote` gives the text), and newline, `&`, `+`, `#`, `?` and spaces are encoded.
- Social has no village data. Loudspeaker follows the BNPB standard text (KRB response; BNPB response outside KRB). An eruption replay renders all four.
- Frozen after approval: changing the area contact, a village or adding one leaves `/outputs` and `/print` unchanged. A pre-Phase 8 approval renders live. The preview follows edits before approval.
- Print escapes HTML and lists the villages. 404 for an unknown draft; the coordinator can read; a login is needed.
- Verification: images, press releases and links from the fixtures, filtered to the volcano; filter params sent; cached (one call each for two requests); one failing section keeps the others; stale frames flagged; 404.

## Manual check

In `/docs`, logged in as `operator`, with the Phase 6 area and villages (every POST needs `XMLHttpRequest` in `x-requested-with`):

1. `GET /api/simulation/candidates` with `code` = `SMR` → copy a `ven_id` from an `"kind": "eruption"` entry. `POST /api/simulation` with `{"kind": "eruption", "code": "SMR", "ven_id": "<ven_id>"}` → note `draft_id`.
2. `GET /api/drafts/{draft_id}/verification` → copy 2 `cameras.items[].image_url` and 1 `seismographs.items[].image_url` into browser tabs: each shows an image. `press_releases.items` lists PVMBG reports.
3. `GET /api/drafts/{draft_id}/outputs` → read `whatsapp[0].text`, `social` and `loudspeaker[0].text`. Copy `whatsapp[0].wa_url` into a browser tab: WhatsApp (Web) opens with the text filled in. Don't send it.
4. Open `http://localhost:8000/api/drafts/{draft_id}/print` in a browser tab (same browser, so you're logged in) → Ctrl+P shows an A4 page.
5. Submit → approve (koordinator, `{"version": <version>}`) → send (operator). `GET /api/drafts/{draft_id}/outputs` → `"frozen": true`, and each `whatsapp[].text` ends its link line with that village's `/r/...` link.

## Exit

For one replayed eruption, all four outputs render and the verification panel shows live images.

## Deviations

- `locked.press_releases` (the Phase 4 placeholder) stays empty. Press releases are shown in the verification panel, since the builder makes no MAGMA calls; the operator can quote one in the notes.
- Seismographs use MAGMA's preview image; the full-size render (one call per station) is not fetched.
- Added `locked.issuer` ("BPBD <regency>") for the loudspeaker "Di sini …" slot and the print header.
- The loudspeaker's response slot reads "dihimbau: <response>" rather than "dihimbau untuk …", because the sourced responses are full sentences.

## Result

- `uv run pytest`: **195 passed** (19 new: 14 outputs, 5 verification).
- Live check on a copy of the dev database (6 budget calls): a Semeru eruption replay (VEN `0a149cce…`, 12 Des 2026 13:57 WIB).
  - Verification: 7 cameras, 3 seismographs, 5 press releases, none stale. Two camera frames (JPEG) and a seismograph (PNG) load with 200.
  - All four outputs rendered. After approve and send, each WhatsApp text carried its own village link, and `wa_url` decoded back to the text.
  - Found and fixed: Jinja dropped some line breaks (after line-ending tags and includes), so some sections ran together.
- Manual check: 3 of the 5 steps run by the user and passed; the rest were covered by the live check above and the tests.
