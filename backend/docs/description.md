# Idea: Geohazard Warning Relay Assistant

> Working concept for MAGMA API Hackathon 2026. Refocused 2026-12-11 after reading BPBD procedures and checking the BNPB and MAGMA products. Evolved from options C + A + D; **D (relay) now leads**, A is built into the messages, C is reduced to the context an operator needs.
>
> **Time budget:** development 10–13 Dec 2026, submission before 14 Dec. Everything below is scoped to fit that.

## 1. One-liner

When MAGMA publishes a volcano level change or eruption (early warning), or a new landslide response or earthquake study (follow-up advisory), the assistant turns it into a ready-to-approve draft in the format BPBD procedures already require, localised per village hazard zone, formats it for every channel the community uses, and tracks which villages confirmed they received it.

**Design-thinking status (2026-12-11):** Empathize (secondary research only, no operator interviewed yet), Define (§2) and Ideate (§5–§7, §10) are done. Next: Prototype, then a light Test (§11).

## 2. Problem

**PVMBG produces the warning; the people who must act on it receive it through a manual human relay, and that relay is where warnings get delayed, distorted or lost.**

Evidence, from official procedures and from PVMBG's own scientists:

1. **The relay is manual and multi-step.** For every warning, Pusdalops PB (BPBD's 24/7 operations centre) must: receive (WhatsApp groups from the volcano observation post, the MAGMA portal) → validate/triangulate → assess → draft → technical review → editorial review → strategic review → leader approval → send to each channel separately → **confirm receipt** (Bali Pusdalops handbook 2023, §3.6–3.7, §5.5.3).
2. **Speed matters and the chain is the bottleneck.** Lesson recorded from Palu 2018: the warning chain must be *"ringkas dan jelas agar Golden Time dapat termanfaatkan"* (Bali handbook §5.2).
3. **Warnings do not always reach people.** *"Masyarakat tidak selalu menerima peringatan dini yang dikeluarkan oleh lembaga terkait"* (BNPB 2012, §2.1). Guidelines ask for *"sistem untuk memverifikasi bahwa peringatan telah mencapai penerima"* (BNPB 2012, Table 3.1) and *"pelapor harus mengonfirmasi laporan telah diterima"* (Bali §3.7.7) — but no tool for this is described; it is done by hand.
4. **Messages get distorted in the relay.** Mount Raung 2015: local BPBDs planned a **20 km evacuation zone from non-mandated sources while CVGHM recommended 3 km**, causing confusion until BNPB aligned plans. Mount Agung 2017: **misinformation triggered unnecessary evacuations** (Andreastuti et al. 2023, PVMBG authors).
5. **Alert levels alone are not understood.** *"Alert levels are only effective when communities understand them and have clear action plans"*; gaps between scientists, officials and residents close only with *"plain, culturally respectful language"* (Andreastuti et al. 2023). BPBD's own editorial check requires unfamiliar terms to come with definitions (Bali §3.7.4).
6. **Recommendations do not reach everyone in the area.** Sinabung, 1 Feb 2014: 16 visitors entered the prohibited 5 km southern exclusion zone at Sukameriah and died in a pyroclastic flow (Andreastuti et al. 2023).
7. **Local leaders misjudge non-volcanic hazards.** Of 60 village chiefs on Ternate, perception matched GIS exposure for eruptions (0% gap) but not for tsunami (−49%), earthquake (−30%) or landslide (−12%) (Lessy et al. 2024). Relayed messages need to say which hazard zones apply to the village, not only the volcano level. The same study notes local authorities *lack a centralized disaster database* and rely on national datasets.

**Today's relay channels are WhatsApp groups.** Observatory posts at Sinabung, Kelimutu and Iya keep WhatsApp groups with district officials, police, BPBD and cultural leaders; PVMBG runs *Info Kebencanaan Geologi*, BNPB runs *Pastigana* (Andreastuti et al. 2023). Bali Pusdalops receives Mount Agung reports via WhatsApp and disseminates via WhatsApp, Facebook, Instagram, web and the Pasebaya community network (Bali §5.5.2).

## 3. The official chain we plug into

```
PVMBG (level + recommendation)            ← source of truth, via MAGMA API
   │  WhatsApp group from observation post, magma.esdm.go.id
   ▼
Pusdalops PB (BPBD prov/kab)               ← OUR PRIMARY USER
   operator: receive → validate → DRAFT → review → APPROVAL → send → CONFIRM
   │  WhatsApp / social media / radio / sirens (army & police)
   ▼
Kecamatan & village posts, community networks (Pasebaya, Kelompok Peringatan Dini)
   │  loudspeaker, kulkul/kentongan, WhatsApp groups          ← SECONDARY USER
   ▼
Residents
```

- Regional government is the **only** party that decides and announces evacuation, based on PVMBG information (Bali §5.5.4). The assistant never issues or alters a warning: it prepares drafts from PVMBG data for a human to approve.
- Volcano level → BPBD tasks are defined per level (Bali Table 5.6) and level → expected public response (BNPB 2012, Table 4.1).

## 4. Users

| User | Today | With the assistant |
|---|---|---|
| Pusdalops operator (piket) | Reads WhatsApp/portal, writes report by hand, posts per channel | Gets a pre-filled draft seconds after MAGMA publishes; edits, submits for approval |
| Pusdalops coordinator / UPTD head | Reviews and approves drafts | Approves in one place; sees what was sent where |
| Village dissemination team / community network | Receives forwarded WhatsApp text | Receives clear message + loudspeaker script; taps "Diterima" (received) |

## 5. Features (MVP for 3 days first)

Module mapping and progress for every feature below: `feature-map.md`.

Coverage: all three PVMBG hazard domains. **Only volcano data is an early warning.** Ground-movement and earthquake records are PVMBG's post-event studies (field response for landslides; geological analysis of earthquakes, with earthquake data from BMKG). They still end in a PVMBG recommendation that BPBD must relay, so they use the same flow as **follow-up advisories** (*tindak lanjut*). Tsunami warnings are BMKG's mandate: drafts show PVMBG's `berpotensi_tsunami` flag but point to BMKG for warnings.

The pipeline is generic; each hazard is an adapter (fetch → normalise → template). If time runs short, cut the earthquake and landslide adapters first; volcano + village zones + verification images is still a complete demo.

### MVP (must ship)
1. **Watcher (detect).** Backend polls `volcano/list` for level changes and `volcano/ven/filter` for eruption notices of the configured volcano(es); `home/esdm` is a cheap trigger for checking new ground-movement responses (filtered to the BPBD's province/regency) and earthquake studies (filtered by distance to the villages). Details are fetched only for what changed. See `backend_architecture.md` §5.
2. **Verification panel.** Bali §3.1 asks operators to triangulate before reporting. Beside each volcano draft: latest CCTV/thermal frame (`volcano/visual`) and seismogram image (`volcano/helicorder`), plus the original MAGMA report link.
3. **Draft generator** using official formats, one template per type (volcano warning, landslide follow-up, earthquake follow-up):
   - Fields required by Bali §3.8.1: title, time, content, **source, disclaimer, Pusdalops contact**; plus update time, hazard, exposed area and next update time (§5.4.4).
   - **Loudspeaker script** filled from the BNPB 2012 §3.2.2 template ("Disini …, berdasarkan kondisi …, … ditetapkan pada status …").
   - PVMBG recommendation quoted **verbatim** (HTML stripped, wording untouched); plain-language glossary attached for technical terms (A).
   - Level-specific checklist for the operator (Bali Table 5.6).
   - Expected community response per level and hazard zone (KRB I/II/III), from Andreastuti et al. 2023 Table 1.
   - "Next update" time from MAGMA's VAR cadence (24 h at Level I–II, 6 h at Level III–IV). Note: Andreastuti Table 1 lists monthly/biweekly/daily/6-hourly report frequency, likely evaluation reports; MAGMA cadence is used for the draft.
   - Related PVMBG press release linked (`press-release?volcode=`) to counter hoaxes (Agung 2017).
4. **Village localisation.** Operator saves village/post points once; `my-location` returns their volcano hazard zone, ground-movement, earthquake and tsunami zones (cached; zones rarely change). Each village's message says which zones apply to it (answers the Ternate perception gap).
5. **Approve → send.** Draft states: draft → submitted → approved → sent, with "returned" sending it back to the operator. Output per channel: WhatsApp text with a share link, social media caption, loudspeaker script, printable A4.
6. **Receipt tracker.** Each message carries a short link; village posts tap "Diterima"; the operator sees who has not confirmed.
7. **Simulation mode.** Replays a past MAGMA event (e.g. a recent level change from `list/status-date` or a past VEN) through the whole flow, clearly labelled "SIMULASI". Needed for the demo since a real level change cannot be scheduled.

### If time allows
- Printable map with the hazard-zone WMS layer (`map-layer/wms`).
- Aviation context: latest VONA (`volcano/vona/latest`) for airport and transport contacts.
- CAP v1.2: consume `public/cap/feed` as an extra detection source; export approved drafts as CAP for interoperability (e.g. future BNPB dashboard volcano module).
- Push to operators via ntfy (open source).
- English fixed-field summary for tourists (Bali §5.3); official recommendation stays in Indonesian, untranslated.

### Not doing
- Automatic sending through WhatsApp Business API (proprietary; would need written approval under Technical Rules §10.5–10.6). Operators send from their own WhatsApp via share link.
- Area dashboard as a product (BNPB is building one, see §7).
- Tsunami warnings (BMKG's mandate).
- Any prediction or re-grading of status.

## 6. MAGMA API mapping

| Pipeline step | Endpoints | Scope |
|---|---|---|
| Detect: trigger for landslide and earthquake checks | `home/esdm` | MVP |
| Detect: volcano | `volcano/list` (levels), `volcano/ven/filter?code=` (eruptions) | MVP |
| Detect: landslide | `ground-movement/filter?province_id=&city_id=` | MVP |
| Detect: earthquake | `earthquake-tsunami/filter` (then distance to villages) | MVP |
| Draft content and recommendation | `volcano/var/:code`, `volcano/ven/:id`, `ground-movement/:id`, `earthquake-tsunami/:id` | MVP |
| Verify | `volcano/visual?volcano_code=`, `volcano/helicorder?volcano_code=` | MVP |
| Counter hoaxes | `press-release?volcode=`, `press-release/:route` | MVP |
| Localise per village | `public/geohazard/my-location?lat=&lng=` | MVP |
| Area setup | `area/provinces`, `area/provinces/:id/cities`, `area/cities/:id/districts`; volcano reference `volcano/list` | MVP |
| Simulation replay | `volcano/list/status-date`, `volcano/var/filter`, `volcano/ven/filter` | MVP |
| Printable map | `public/geohazard/map-layer/layers`, `public/geohazard/map-layer/wms` | Stretch |
| Aviation context | `volcano/vona/latest` | Stretch |
| CAP in / out | `public/cap/feed`, `public/cap/ven/:uuid` | Stretch |

## 7. Positioning vs existing systems

| System | What it does | Gap we fill |
|---|---|---|
| **MAGMA Indonesia app** (PVMBG, new version 22 Oct 2026) | Citizen-facing: status, location awareness, CCTV, seismogram, CAP | Nothing for the BPBD relay step |
| **BNPB Dashboard Peringatan Dini** (peringatandini.bnpb.go.id, 2026) | Area-level warning map; only **flood** live; **landslide and volcano "Segera hadir"**; has login, share, Lapor Banjir | Monitoring, not drafting/approval/receipt; volcano not live yet |
| **SIK Bali** (sik.bpbdbali.com, has API) | BPBD Bali's incident records and reporting | Recording, not MAGMA-driven drafts; possible integration target |
| **WhatsApp groups** | The actual relay channel | No format, no approval trail, no receipt tracking |

To verify: BNPB dashboard share button and logged-in features; MAGMA app notification targeting.

## 8. Literature and source basis

| Source | Used for |
|---|---|
| Andreastuti, Paripurno, Subandriyo, Syahbana & Prayoga (2023), *Volcano disaster risk management during crisis: implementation of risk communication in Indonesia*, Journal of Applied Volcanology 12:3. https://doi.org/10.1186/s13617-023-00129-2 | Problem 4, 5, 6; WhatsApp as relay channel; level × hazard-zone response table. Authors from CVGHM/PVMBG. |
| Lessy, Lassa & Zander (2024), *Understanding Multi-Hazard Interactions and Impacts on Small-Island Communities: Insights from the Active Volcano Island of Ternate, Indonesia*, Sustainability 16:6894. https://doi.org/10.3390/su16166894 | Problem 7; village-chief perception gap per hazard; no centralized local disaster database. |
| BPBD Provinsi Bali (2023), *Buku Panduan Personil UPTD Pengendalian Bencana Daerah BPBD Provinsi Bali*, Edisi Kedua. https://siapsiaga.or.id/wp-content/uploads/2024/07/Panduan-Pusdalops-PB-2023-Bali-Edisi-2.pdf | Problem 1–3, 5; the chain (§3); draft fields; level tasks. |
| BNPB (2012), *Pedoman Sistem Peringatan Dini Berbasis Masyarakat*. | Problem 3; loudspeaker template; level → response; receipt verification requirement. |
| BPBD Kota Banda Aceh, *Pedoman Umum Prosedur Operasi Standar Pusdalops PB* (adapted from BPBD Sumatera Barat, c. 2011). | Operator roles; authorisation before dissemination; tsunami timing. Older, partly inconsistent document. |
| BPBD Kabupaten Banjarnegara (2026), *SOP Pengorganisasian, Pemasangan dan Pengujian Sistem Peringatan Dini*, No. 000.8.3.3/0014/SOP/PK/BPBD/2026. | Shows regency "early warning" SOPs focus on hardware; no digital relay SOP found. |
| Pradhan, Dikshit, Lee & Kim (2023), *An explainable AI (XAI) model for landslide susceptibility modeling*, Applied Soft Computing. https://doi.org/10.1016/j.asoc.2023.110324 | Transparency principle behind the glossary/explanations (applied to official information, not to an ML model). |
| Khan et al. (2023), *A Systematic Review of Disaster Management Systems: Approaches, Challenges, and Future Directions*, Land 12(8):1514. https://doi.org/10.3390/land12081514 | General design patterns only (decision support, awareness, standards: refs [6], [99], [108], [124], [125]); flood domain. |

## 9. Compliance constraints that shape the build

- All MAGMA calls via our backend; token stored server-side; log in once.
- Server-side cache; 60 req/min, 5,000 req/day; no polling under 3 s (watcher runs every few minutes).
- Level and recommendation exactly as MAGMA returns them; never re-graded, predicted or paraphrased as official.
- Every draft and view: "MAGMA Indonesia, PVMBG", issue/update time, "bukan kanal peringatan resmi PVMBG".
- Human approval before anything is marked sent; the app does not decide evacuation.
- Stale cache flagged; no PVMBG/Badan Geologi/ESDM/BNPB logos.
- Open-source components only; no proprietary messaging API.
- Validate inputs; sanitise any HTML from the API; authentication on approval/admin functions; HTTPS for the demo.

## 10. Option history

Original weighing (before refocus) scored C + A + D at 4.60. After finding the BNPB dashboard (area board on its roadmap) and the BPBD procedures (relay step manual, requirements explicit), C's innovation and sustainability drop and D becomes the differentiator. With the expanded coverage (all three PVMBG hazard domains plus verification, localisation and hoax endpoints) the D-first concept scores about 4.28 (relevance 5, innovation 4, API use 4.5, technical 4, sustainability 3.5) versus 3.65 for the original C + A + D and 3.05 for A + D for citizens, rescored with the same knowledge. Rejected earlier: own landslide ML model (no data, competes with official zones), evacuation routing (no data), LLM as core (proprietary approval, misreported-status risk).

## 11. Next steps: Prototype and Test

**Platform and stack (decided 2026-12-11):** responsive web app; team knows Python and TypeScript.
- **Backend (Python 3.12):** FastAPI, httpx (MAGMA client), APScheduler (in-process watcher), SQLModel + SQLite, nh3 (HTML sanitising), argon2-cffi (passwords), pydantic-settings (env). Village links use random codes stored in the database. Architecture: `backend_architecture.md`. Tests with pytest.
- **Operator console (TypeScript):** Vite + React, React Router, TanStack Query; API types generated from FastAPI's OpenAPI with openapi-typescript. Built to static files and served by FastAPI on the same origin (no CORS; HttpOnly session cookie).
- **Village confirmation page:** tiny server-rendered HTML from FastAPI (Jinja2), no JavaScript bundle, works on weak connections; one "Diterima" button.
- **Printable A4:** HTML with print CSS.
- **Deploy:** Docker Compose (app + Caddy for automatic HTTPS) on one VPS.
- **Audit:** pip-audit + npm audit.
- **Stretch:** Leaflet + OpenStreetMap + MAGMA WMS; ntfy.
- Diagrams: `docs/relay-assistant.drawio` (use case, high-level user flow, detailed activity).

**Prototype plan**
- **Day 1, backend (riskiest first):** token store (token reused until `expired_at`; at most 1 successful login per hour), rate-limited cached MAGMA client, volcano watcher (`volcano/list`, `ven/filter`), volcano adapter, simulation mode.
- **Day 2, the flow:** draft templates, draft → approved → sent states, per-channel outputs, receipt links, village localisation (`my-location`), verification panel.
- **Day 3, morning:** earthquake and landslide adapters, if on schedule.
- **Day 3, afternoon:** HTTPS deploy, attribution and disclaimer on every view, dependency audit, `.env.example`, README, AI-use disclosure.

**Test (light, alongside days 2–3)**
- Show the clickable flow to 2–3 real intermediaries (Pusdalops/BPBD operator, Destana or Pasebaya volunteer, village official).
- Ask: "From PVMBG's status change to your WhatsApp post, how long does it take, and which step is slowest?" Then have them try a draft.
- Fallback if nobody is reachable: time the simulated event from MAGMA update to an approved message, and compare with doing the same steps by hand from the Bali handbook.
- Quotes from these conversations go into the submission's problem section.

**Known weak spots to address:** no primary user validation yet; the detection step is the weakest claim, because the MAGMA app already sends notifications. The defensible gap is drafting, review, multi-channel posting and receipt checking.

---

## Appendix: earlier literature excerpts

Kept for reference; these do not carry the problem statement.

**A Systematic Review of Disaster Management Systems: Approaches, Challenges, and Future Directions** (Khan et al., 2023), https://doi.org/10.3390/land12081514

> Natural catastrophes such as earthquakes, tsunamis, floods, forest fires, plane crashes, and viruses are becoming more common, posing major challenges not just for the public but for government organizations in charge of disaster management and preparedness. Recent failures to respond to natural disasters, such as the H1N1 pandemic (i.e., the management of the swine flu) which arrived on Australian shores through the cruise ship industry in 2009 [1] and the earthquake in Haiti have sparked concern. In Victoria, Australia, bushfires have been a recurring challenge, often exacerbated by a lack of timely availability of skilled resources and a failure to harness the potential for skill reuse. Such shortcomings in disaster management can lead to catastrophic outcomes [2]. Frequently, the potential for skill reuse is neglected with disastrous consequences. Therefore, utilizing the disaster management metamodel, in this work we suggest a method for integrating disaster management information to develop a flood and disaster support system that incorporates several disaster management (DM) operations tailored to a particular disaster. This strategy is inspired by method engineering, a knowledge management practice in software engineering

**Landslide Hazard Index Assessment Using GIS and AHP in Tapalang, Mamuju, West Sulawesi Province, Indonesia** (Widiastuti, Widodo, Tumpu, Hatta & Alimuddin, 2025), https://doi.org/10.48084/etasr.10835

> Landslides represent a common natural hazard, leading to substantial infrastructure damage, loss of life, and economic setbacks. The increasing frequency and intensity of these events have been linked to various factors, including climate change, deforestation, and urban expansion into vulnerable areas. Understanding and assessing landslide hazards is imperative for an effective disaster risk reduction and sustainable land-use planning [1-3]. The integration of advanced technologies has improved the accuracy of landslide hazard assessments.

**Developing ground motion prediction models for West Java: A machine learning approach to support Indonesia's earthquake early warning system** (Rachmadan, Koeshidayatullah & Kaka, 2025), https://doi.org/10.1016/j.acags.2024.100212

> Earthquakes present significant hazards, leading to widespread destruction, and loss of life. Thus, areas with high seismic activity require robust systems or technologies to mitigate these disasters and minimize casualties. The Earthquake Early Warning System (EEWS), stands out as a crucial life-saving tool designed to meet this challenge (Mittal et al., 2022).
