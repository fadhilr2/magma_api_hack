# FE2: Inbox, draft view, workflow, simulation

> **Status:** Done, 2026-12-12
> **References:** docs/frontend-phases.md FE2; backend `app/api/routes_drafts.py`, `app/workflow/service.py` (RULES), `app/simulation/service.py`

## Context
The core demo: everything after a MAGMA event happens in the browser.
- The operator replays an event, reads the draft, edits it and submits it.
- The coordinator approves it or returns it.
- The operator sends it.

No backend changes.

## Scope
- `src/api/types.ts` (draft, candidate, volcano and area types) and `src/api/drafts.ts` (query hooks plus one action mutation).
- `src/pages/Inbox.tsx`, `DraftView.tsx`, `Simulation.tsx`; `src/components/draft.tsx` (StatusBadge); `src/lib/format.ts` (status labels, WIB time).

## Design
- **Inbox** (`/`):
  - status tabs with counts, filtered on the client from one `GET /api/drafts?limit=200`, refreshed every 30 s;
  - the operator starts on "Perlu tindakan" (needs action: draft, returned, approved); the coordinator on "Menunggu persetujuan" (waiting for approval);
  - a "Sembunyikan simulasi" (hide simulations) checkbox;
  - rows show SIMULASI, title, level, "+n erupsi", "Data baru", id/version, status and time.
- **Draft view** (`/drafts/:id`):
  - Header: SIMULASI, status, version, title; a "Data baru" banner.
  - **Action bar** follows the backend RULES table:
    - operator: Ajukan (submit; disabled while there are unsaved edits), Kirim (send, with a confirm that names the village count), Bangun ulang (rebuild, with a confirm);
    - coordinator: "Setujui versi n" (approve, sends the version on screen), Kembalikan (return; asks for a note, required).
    - Confirmations appear inline, not as browser dialogs.
  - **Message**: `body` as text in `<pre>`, marked frozen after approval. Below it, folded sections: Catatan sistem (system notes), Tugas Pusdalops per level (Pusdalops tasks), Riwayat (history).
  - **Operator fields**: contact, a note for everyone, a village checklist with KRB label and an optional note per village.
    - Editable only by the operator while the status is Draf or Dikembalikan; otherwise read-only.
    - "Simpan" (save) sends only the changed fields with the version.
    - A new version from anywhere resets the form (`key={version}` on the workspace).
    - A returned draft shows the coordinator's note in amber; a sent draft shows how many villages got a link and how many confirmed.
  - A 409 shows "Draf sudah berubah, muat ulang" (the draft changed, reload) and refetches the draft.
- **Simulation** (`/simulation`, operator):
  - the volcano list puts the area's watched volcanoes first and preselects the first one;
  - "Muat kejadian" (load events) is an explicit button because it costs a MAGMA call;
  - results are grouped as level change and eruptions of the last 30 days, each with "Putar ulang" (replay), which opens the resulting draft.

## Manual check
Backend on `:8000` with at least one village saved; `npm run dev`; open http://localhost:5173.
1. **Operator → Simulasi:** pick Semeru (or a watched volcano), Muat kejadian, then Putar ulang on an eruption. You land on the draft: SIMULASI, Draf, versi 1, with the message and your villages.
2. Change the contact and untick one village. "Ajukan" is disabled and an amber note says to save first. Click Simpan → versi 2, and the message shows "Desa/kelurahan (n−1)".
3. Click Ajukan → "Menunggu persetujuan"; the operator's buttons are gone.
4. **Keluar → koordinator:** Persetujuan lists the draft. Open it, Kembalikan, write a note, confirm → Dikembalikan.
5. **Keluar → operator:** Kotak masuk shows it under "Perlu tindakan", with the note in amber. Edit, Simpan, Ajukan.
6. **Koordinator:** "Setujui versi n" → Disetujui; the message is marked "Dibekukan saat disetujui".
7. **Operator:** Kirim, then "Ya, kirim" → Terkirim, with "n desa menerima tautan, 0 sudah mengonfirmasi". Riwayat lists every step.
8. Optional 409: open the same draft in two tabs as operator, save in one, then save in the other → "Draf sudah berubah, muat ulang", and the form reloads.

## Exit
In the browser only: replay an eruption → edit → submit → return → edit → submit → approve → send.

## Deviations
- The inbox filters on the client from one call, instead of one call per tab, so every tab shows its count. The limit is 200 drafts, which is plenty for a demo.
- Dev-server proxy check: a second Vite dev server can't run beside the user's (Vite 8 allows one per project). The live check went straight to the test backend, which also serves the new build. The proxy was already verified in FE1.

## Result
- `npm run typecheck`, `lint` and `build` pass (JS 321 kB, 100 kB gzip). Backend unchanged (203 tests).
- **Live check** (copy of the Phase 8 scratch DB; backend on :8018 serving the build; operator and koordinator sessions). The exact calls and bodies the UI sends:
  - SMR candidates gave 16 (15 eruptions); replay → draft 8 with 3 villages;
  - edit → v2; a stale edit gave 409; submit; operator approve gave 403; return; edit → v3; submit; approve → frozen, approved_version 3; send → `{total: 3, opened: 0, confirmed: 0}`;
  - log: created, edit, submit, return, edit, submit, approve, send.
- `/`, `/drafts/1` and `/simulation` serve the console.
- **Found while testing:** the backend can return `selected_village_ids` unsorted. The form compares selections and note keys by content, so re-ticking a village isn't an unsaved change.
- **Found by the user:** drafts made before backend Phase 6 have no `locked.villages`, so the draft page crashed and showed a blank page (drafts 1–4 in the dev DB).
  - `useDraft` now fills missing lists (villages, notes, attached eruptions, log, editable fields) with empty defaults.
  - Every screen sits in an error boundary, so a crash shows a red message instead of a blank page.
  - A non-numeric id (e.g. `/drafts/{id}`) shows "Alamat draf tidak valid" (invalid draft address).
- **Found by the user:** `level_tasks.source` is a citation object (citation, table, section, url, checked), not a string, so rendering it crashed. Typed as `RefSource` and shown as citation + table + document link ("belum dicocokkan dengan PDF", not yet checked against the PDF, while `checked` is false). Every other printed field was then checked against the 8 drafts in the dev DB: all text.
- The browser walk-through (manual check 1–8) is for the user.
- Carried forward: FE3 (Verifikasi, Keluaran and Penerimaan tabs on the draft view).
