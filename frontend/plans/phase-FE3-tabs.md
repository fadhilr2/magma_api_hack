# FE3: Verification, outputs and receipts tabs

> **Status:** Done, 2026-12-12
> **References:** docs/frontend-phases.md FE3; backend `app/drafting/verification.py`, `app/drafting/outputs.py`, `app/dissemination/service.py`

## Context
FE2 made the draft page work end to end. FE3 adds one tab for each of the remaining steps:
- **check** the event before submitting (Verifikasi);
- **post** the ready texts after sending (Keluaran);
- **follow** which villages confirmed (Penerimaan).

No backend changes.

## Scope
- `src/pages/draft/VerificationTab.tsx`, `OutputsTab.tsx`, `ReceiptsTab.tsx`; `src/components/CopyButton.tsx`.
- `src/pages/DraftView.tsx` (tab bar); `src/api/types.ts` (`Section`, `Verification`, `Outputs`, `Receipts`); `src/api/drafts.ts` (`useVerification`, `useOutputs`, `useReceipts`).

## Design
- **Tab bar** under the message and operator fields. The open tab is in the URL (`?tab=verifikasi|keluaran|penerimaan`).
  - Nothing is open before sending, so no MAGMA calls happen until you ask. A sent draft opens on Penerimaan.
  - Clicking the open tab closes it.
  - Each tab fetches only while open.
  - A workflow action refreshes the outputs and receipts (edits change the preview; sending makes the links).
- **Verifikasi**:
  - MAGMA report links;
  - camera and seismograph grids (`<img loading="lazy">`, a click opens the full image); a frame older than an hour gets a "lama" (old) badge; a broken image shows "Gambar tidak tersedia" (image not available);
  - PVMBG press releases.
  - Each section shows its own MAGMA error, or "data cache, diambil …" (cached data, fetched at …) when stale. "Muat ulang" (reload) refetches.
- **Keluaran** (outputs):
  - Per village, the WhatsApp text with Salin (copy) and Buka WhatsApp (`wa.me` share link); the social caption with Salin; per village, the loudspeaker script with Salin; Cetak A4 (print A4) opens `/api/drafts/{id}/print`.
  - A header says whether this is a preview or the frozen approved text, and that village links appear after sending.
  - `CopyButton` uses the clipboard API; if blocked, it says "Gagal, salin manual" (failed, copy by hand).
- **Penerimaan** (receipts):
  - "n dari N desa sudah konfirmasi" (n of N villages confirmed), opened count, and a progress bar, refreshed every 15 s;
  - per village: confirmed (time, note) / opened, not confirmed / not opened, "n menit sejak kirim" (minutes since sending), the village contact for unconfirmed ones, Salin tautan (copy link), Buka (open);
  - unconfirmed villages first (the server's order).

## Manual check
Backend on `:8000`, `npm run dev`, logged in as operator.
1. Open a draft that isn't sent → tabs Verifikasi and Keluaran, none open.
2. **Verifikasi** → camera and seismograph images load; press releases link to MAGMA. "Muat ulang" refetches.
3. **Keluaran** → one WhatsApp card per selected village, saying "tautan desa dibuat saat pesan dikirim" (the village link is made when the message is sent).
   - Untick a village in the operator fields and Simpan → its card disappears.
   - Cetak A4 opens the print page.
4. Take the draft through approval and send (FE2 steps) → the page opens on **Penerimaan**: "0 dari N desa sudah konfirmasi".
5. Keluaran → each WhatsApp text now ends with its village link. Salin, then paste somewhere → the full text. Buka WhatsApp opens WhatsApp Web with the text.
6. Penerimaan → Buka on one village (or Salin tautan → private window) → tap Diterima. Within 15 s the row turns green and the count goes up.

## Exit
For a sent draft: copy a WhatsApp text, open one village link in a private window, confirm, and see the count change.

## Deviations
- Tabs start closed before sending (the plan said "no tab open"), and a click on the open tab closes it again, so the verification images stop loading when not needed.

## Result
- `npm run typecheck`, `lint` and `build` pass. Backend unchanged.
- **Live check** (scratch DB copy, backend on :8018 serving the build, sent SIMULASI draft 8 for Semeru with 3 villages):
  - verification: 7 cameras, 3 seismographs, 5 press releases, 1 report link; no section errors;
  - camera images answer 200 `image/jpeg`;
  - outputs: frozen, 3 WhatsApp texts each containing its village link, `wa_url` built, 3 loudspeaker scripts, social caption 1,450 characters;
  - `/print` 200;
  - receipts 0/3; then I opened one village page and confirmed through its form (with CSRF) → 1/3, opened 1, and the confirmed village with its note ("Diterima posko") moved to the bottom;
  - `/drafts/8?tab=keluaran` serves the console.
- The browser steps (1–6) are for the user.
- Carried forward: FE4 (Wilayah, Desa, Sistem screens).
