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
