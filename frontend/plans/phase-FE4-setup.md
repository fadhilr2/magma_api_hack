# FE4: Wilayah (area), Desa (villages) and Sistem (system) screens

> **Status:** Done, 2026-12-12
> **References:** docs/frontend-phases.md FE4; backend `app/api/routes_config.py`, `routes_villages.py`, `routes_health.py`, `app/localise/`

## Context
FE1–FE3 cover the alert flow; setup still needed `/docs`. FE4 adds the setup screens and a full system page, so the demo runs from the console alone. Last frontend phase. No backend changes.

## Scope
- `src/pages/Area.tsx`, `Villages.tsx`, `Health.tsx` (expanded from FE1); `src/components/ZoneChips.tsx`.
- `src/api/setup.ts` (area, reference lists, villages); `src/api/types.ts` (full `Area`, `Region`, `Zones`, `Village`, `Health`).
- `Simulation.tsx` uses the shared hooks; `lib/format.ts` adds `LEVEL_TERM`.

## Design
- **Wilayah** (area):
  - operator form: province → regency (reloads with the province), watched volcanoes (search box, checked first, current level shown, Siaga/Awas in red), Pusdalops contact, earthquake radius;
  - Simpan (save) → "Tersimpan" (saved), or the server's 422 message;
  - an amber banner while the area isn't set (the `.env` fallback codes);
  - the coordinator gets a read-only summary.
- **Desa** (villages):
  - a list with zone chips (KRB coloured by level and the volcano's name, volcano advisory, ground movement, earthquake, tsunami; MAGMA's remark on hover), coordinates linked to OpenStreetMap, regency, contact role and when the zones were fetched;
  - "Tampilkan desa nonaktif" (show inactive) toggle;
  - operator actions: Tambah (add), Ubah (edit inline, sends only changed fields), Perbarui zona (refresh zones), Nonaktifkan (deactivate, with an inline confirm);
  - after a save, the server's warnings (e.g. coordinates in another regency) show in amber;
  - the latitude field accepts a pasted "lat, lng"; both coordinates are range-checked on the client with the backend's Indonesia limits;
  - the contact field says it's a role, not a phone number.
- **Sistem** (system):
  - MAGMA: status, token, last login, next allowed login, failures, last success/failure, cache;
  - daily quota bar with a soft-cap marker and what each cap does;
  - watcher: status, watched volcanoes, a job table (last run, ok/skipped/failed, new events, note);
  - recent MAGMA calls (time, path, cache/HTTP/stale status, duration);
  - refreshed every 30 s, plus "Muat ulang" (reload).

## Manual check
Backend on `:8000`, `npm run dev`, logged in as operator.
1. **Wilayah:**
   - Pick Jawa Tengah, then Kabupaten Magelang. Search "mer", tick Merapi, fill the contact, then Simpan → "Tersimpan".
   - Sistem → "Gunung dipantau" shows MER.
2. **Desa → Tambah desa:**
   - Add three villages: Desa Atas (paste `-7.56, 110.41` into Lintang, which fills both fields), Desa Tengah `-7.59, 110.35`, Desa Bawah `-7.61, 110.32`.
   - Expect the chips KRB III · MERAPI, KRB II · MERAPI, and "Di luar KRB" (outside KRB).
3. Add a point in the city (`-7.48, 110.22`) → amber warning "Koordinat berada di KOTA MAGELANG, bukan KABUPATEN MAGELANG". Nonaktifkan it.
4. Try latitude `20` → red hint, and Simpan is disabled.
5. **Simulasi:** Merapi → Muat kejadian → Putar ulang on the level change → the draft shows the 3 villages with their KRB labels and your contact.
6. Log in as koordinator → Wilayah and Desa are read-only.

## Exit
Set up the area and 3 villages from the UI alone, then run the FE2 flow and see the village sections.

## Deviations
- **Watched volcanoes:** the console requires at least one; the backend accepts an empty list, but a BPBD that watches nothing makes no sense.
- **Feature map:** the B rows have no screen column, so only F4 was updated there; B2 and B5 are covered by this plan and the README index.

## Result
- `npm run typecheck`, `lint` and `build` pass. Backend unchanged.
- **Live check** from an unconfigured start: a scratch DB with the area, villages, drafts and events removed, keeping the stored MAGMA token and the accounts. Backend on :8018 serving the build.
  - **Area:** `configured: false` (the `.env` fallback) at first. Lists: 38 provinces → JAWA TENGAH; 35 regencies → KABUPATEN MAGELANG; 69 volcanoes. Saved with MER → `configured: true`; an unknown code → 422.
  - **Villages:** created with KRB 3, KRB 2 and none. A point in KOTA MAGELANG gave the warning "Koordinat berada di KOTA MAGELANG, bukan KABUPATEN MAGELANG."; latitude 20 → 422.
  - **Changes:** rename, refresh zones and deactivate all worked; the list shows 3 villages, or 4 with inactive.
  - **Replay:** the MER level change → a draft whose villages are Desa Atas Baru (KRB III), Desa Bawah (outside), Desa Tengah (KRB II), and whose contact is the saved one.
  - **Health:** watched `['MER']`, 17 recent calls, cache counts.
  - `/area`, `/villages` and `/health` serve the console.
- **Found while building:** the watcher's job names are `poll_volcano_levels` and `poll_eruptions`; the Sistem page labels them by those names.
- **Browser check by the user, 2026-12-12:** passed, including step 3 (regency warning, then deactivate).
- The frontend phases are complete. Next: backend Phase 9 (landslide and earthquake), then Phase 10 (hardening and deploy).
