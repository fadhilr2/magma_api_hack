// Response shapes of the backend (its routes return plain dicts, so OpenAPI
// doesn't describe them). Mirror of the backend code named on each type.

export type Role = 'operator' | 'coordinator'

/** backend/app/auth/service.py CurrentUser.out() */
export type User = { username: string; display_name: string; role: Role }

/** backend/app/api/routes_health.py (fields the console uses) */
export type Health = {
  status: string
  watcher: {
    enabled: boolean
    running: boolean
    watched_codes: string[]
    jobs: Record<string, { last_run_at: string; ok: boolean; events_created: number; error: string | null; note: string | null; skipped: boolean }>
  }
  magma: {
    status: 'ok' | 'degraded' | 'unavailable' | 'not_configured'
    credentials_configured: boolean
    budget: { utc_day: string; used_today: number; soft_cap: number; hard_cap: number; paused_until: string | null }
    last_success_at: string | null
    last_failure: string | null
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

/** backend/app/simulation/service.py candidates() */
export type Candidate =
  | { kind: 'level_change'; code: string; name: string; level: number | null; level_label: string | null; since: string | null; label: string }
  | { kind: 'eruption'; code: string; name: string | null; ven_id: string; level_label: string | null; occurred: string; label: string }

/** backend/app/localise/area.py AreaService.volcanoes() */
export type Volcano = { code: string; name: string; level: number | null }

/** backend/app/localise/area.py area_dict() (fields the console uses) */
export type Area = { configured: boolean; volcano_codes: string[]; pusdalops_contact: string }

/** One part of the verification panel: its own error and freshness (backend verification._section). */
export type Section<T> = { items: T[]; error: string | null; stale: boolean; fetched_at: string | null }

/** backend/app/drafting/verification.py VerificationService.for_draft() */
export type Verification = {
  draft_id: number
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
