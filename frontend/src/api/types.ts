// Response shapes of the backend (its routes return plain dicts, so OpenAPI
// doesn't describe them). Mirror of the backend code named on each type.

export type Role = 'operator' | 'coordinator'

/** backend/app/auth/service.py CurrentUser.out() */
export type User = { username: string; display_name: string; role: Role }

/** One watcher job's last run (backend/app/watcher/jobs.py Watcher._record) */
export type JobState = { last_run_at: string; ok: boolean; events_created: number; error: string | null; skipped: boolean; note: string | null }

/** backend/app/api/routes_health.py */
export type Health = {
  status: string
  watcher: { enabled: boolean; running: boolean; watched_codes: string[]; jobs: Record<string, JobState> }
  magma: {
    status: 'ok' | 'degraded' | 'unavailable' | 'not_configured'
    credentials_configured: boolean
    token: {
      present: boolean
      app_id_expires: string | null
      last_login_at: string | null
      next_login_allowed_at: string | null
      failed_logins_last_hour: number
      last_error: string | null
    }
    budget: { utc_day: string; used_today: number; soft_cap: number; hard_cap: number; paused_until: string | null }
    cache: { entries: number; expired: number }
    last_success_at: string | null
    last_failure: string | null
    recent_calls: { at: string; path: string; status: number | string; duration_ms: number; cached: boolean }[]
  }
}

export type Status = 'draft' | 'submitted' | 'returned' | 'approved' | 'sent'

/** backend/app/api/routes_drafts.py draft_summary() */
export type DraftSummary = {
  id: number
  status: Status
  version: number
  title: string | null
  hazard: string
  subtype: string
  subject_code: string | null
  level_label: string | null
  simulated: boolean
  new_data: boolean
  attached_eruptions: number
  created_at: string
  updated_at: string
}

/** backend/app/drafting/builder.py village_section() */
export type VillageSection = {
  id: number
  name: string
  kecamatan: string | null
  contact_label: string | null
  zones_available: boolean
  krb_label: string | null
  /** Follow-ups (landslide, earthquake): the village's zone for that hazard, in one line */
  zone_line?: string | null
  distance_km?: number | null
  other_krb: { label: string | null; volcano_name?: string } | null
}

/** Citation of a reference table (backend/app/drafting/reference/*.yaml `source`) */
export type RefSource = {
  citation: string
  table?: string
  section?: string
  url?: string
  checked?: boolean
}

/** backend/app/drafting/builder.py build_locked() (fields the console uses) */
export type Locked = {
  title: string
  level_label: string | null
  simulated: boolean
  recommendation: string | null
  event_time_label: string | null
  source_url: string | null
  issued_label: string | null
  next_update_label: string | null
  notes: string[]
  attached_eruptions: unknown[]
  level_tasks: { term: string; items: string[]; source: RefSource } | null
  villages: VillageSection[]
}

/** backend/app/drafting/builder.py default_editable() */
export type Editable = {
  pusdalops_contact: string
  notes: string
  village_notes: Record<string, string>
  selected_village_ids: number[]
}

export type LogEntry = {
  action: string
  user: string | null
  from_status: Status | null
  to_status: Status | null
  version: number
  note: string | null
  at: string
}

/** backend/app/api/routes_drafts.py draft_detail() */
export type DraftDetail = DraftSummary & {
  event_id: number
  event_ids: number[]
  new_data_note: string | null
  approved_version: number | null
  approved_by: string | null
  approved_at: string | null
  sent_at: string | null
  sent_by: string | null
  locked: Locked
  editable: Editable
  body: string
  body_frozen: boolean
  receipts_summary: { total: number; opened: number; confirmed: number } | null
  log: LogEntry[]
}

export type Hazard = 'volcano' | 'ground_movement' | 'earthquake'

/** backend/app/simulation/service.py candidates() */
export type Candidate =
  | { kind: 'level_change'; code: string; name: string; level: number | null; level_label: string | null; since: string | null; label: string }
  | { kind: 'eruption'; code: string; name: string | null; ven_id: string; level_label: string | null; occurred: string; label: string }

/** backend/app/simulation/service.py ground_movement_candidates() / earthquake_candidates() */
export type FollowUpCandidate =
  | { kind: 'landslide'; source_id: string; label: string; place: string | null; occurred: string | null; time_zone: string | null; in_area: boolean }
  | {
      kind: 'earthquake'
      source_id: string
      label: string
      magnitude: number | null
      depth_km: number | null
      place: string | null
      occurred: string | null
      time_zone: string | null
      tsunami_potential: boolean
      nearest_village: string | null
      distance_km: number | null
      in_radius: boolean
    }

/** backend/app/localise/area.py AreaService.volcanoes() */
/** province_ids: MAGMA provinces named in the volcano's own province text (backend/app/localise/area.py) */
export type Volcano = { code: string; name: string; level: number | null; province: string; province_ids: string[] }

/** backend/app/localise/area.py area_dict(); configured=false means the .env fallback */
export type Area = {
  configured: boolean
  province_id: string | null
  province_name: string | null
  city_id: string | null
  city_name: string | null
  volcano_codes: string[]
  eq_radius_km: number
  pusdalops_contact: string
  updated_at: string | null
}

/** MAGMA area lists (GET /api/ref/provinces, /api/ref/provinces/{id}/cities) */
export type Region = { id: string; name: string }

/** backend/app/localise/wilayah.py: a desa and its centre point (null when the source has none) */
export type DesaPoint = { name: string; lat: number | null; lng: number | null }

/** backend/app/localise/service.py parse_zones() */
export type Zones = {
  provinsi: string | null
  kab_kota: string | null
  krb: { volcano_name: string | null; level: number; remark: string | null } | null
  volcano_advisory: { name: string | null; remark: string | null } | null
  ground_movement: { level: string | null; keterangan: string | null } | null
  earthquake: { kelas: string | null; keterangan: string | null } | null
  tsunami: { level: string | null; wilayah: string | null; tahun: string | null } | null
}

/** backend/app/localise/service.py village_dict(); writes add `warnings` */
export type Village = {
  id: number
  name: string
  kecamatan: string
  lat: number
  lng: number
  contact_label: string
  zones: Zones | null
  zones_fetched_at: string | null
  zones_error: string | null
  active: boolean
  created_at: string
  updated_at: string
  warnings?: string[]
}

export type VillageFields = { name: string; kecamatan: string; lat: number; lng: number; contact_label: string }

/** One part of the verification panel: its own error and freshness (backend verification._section). */
export type Section<T> = { items: T[]; error: string | null; stale: boolean; fetched_at: string | null }

/** backend/app/drafting/verification.py VerificationService.for_draft() */
export type Verification = {
  draft_id: number
  hazard: Hazard
  subject_code: string | null
  subject_name: string | null
  reports: { label: string | null; url: string }[]
  cameras: Section<{ id: string | number | null; station: string | null; sensor: string | null; captured_at: string | null; image_url: string | null; stale: boolean }>
  seismographs: Section<{ scnl: string | null; station: string | null; channel: string | null; image_url: string | null }>
  press_releases: Section<{ title: string | null; date: string | null; letter_number: string | null; url: string | null }>
}

/** backend/app/api/routes_drafts.py get_outputs() */
export type Outputs = {
  draft_id: number
  status: Status
  frozen: boolean
  whatsapp: { village_id: number; name: string; text: string; link: string | null; wa_url: string }[]
  social: string
  loudspeaker: { village_id: number; name: string; text: string }[]
}

/** backend/app/dissemination/service.py ReceiptService.receipts() */
export type Receipts = {
  draft_id: number
  status: Status
  sent_at: string | null
  total: number
  opened: number
  confirmed: number
  villages: {
    village_id: number
    name: string
    link: string
    sent_at: string
    opened_at: string | null
    confirmed_at: string | null
    confirmer_note: string | null
    minutes_since_sent: number
  }[]
}
