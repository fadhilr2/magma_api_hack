// Thin wrapper over fetch for the console API (backend: /api, session cookie).
// Every call sends X-Requested-With: the backend refuses state-changing calls without it (CSRF).

export class ApiError extends Error {
  status: number
  detail: string

  constructor(status: number, detail: string) {
    super(detail)
    this.status = status
    this.detail = detail
  }
}

type Options = { method?: 'GET' | 'POST' | 'PUT' | 'PATCH' | 'DELETE'; body?: unknown }

/** Called on a 401 from any call except login: the session is gone. */
let onUnauthorized: () => void = () => {}
export function setUnauthorizedHandler(fn: () => void) {
  onUnauthorized = fn
}

/** FastAPI's `detail`: a string, or a list of validation errors (422). */
function readDetail(body: unknown, fallback: string): string {
  const detail = (body as { detail?: unknown } | null)?.detail
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail)) {
    return detail
      .map((d: { loc?: unknown[]; msg?: string }) => {
        const field = (d.loc ?? []).filter((x) => x !== 'body').join('.')
        return field ? `${field}: ${d.msg}` : (d.msg ?? '')
      })
      .join('; ')
  }
  return fallback
}

export async function api<T>(path: string, { method = 'GET', body }: Options = {}): Promise<T> {
  let res: Response
  try {
    res = await fetch(path, {
      method,
      credentials: 'include',
      headers: {
        'X-Requested-With': 'XMLHttpRequest',
        ...(body !== undefined ? { 'Content-Type': 'application/json' } : {}),
      },
      body: body !== undefined ? JSON.stringify(body) : undefined,
    })
  } catch {
    throw new ApiError(0, 'network')
  }
  if (res.status === 204) return undefined as T
  const data: unknown = await res.json().catch(() => null)
  if (!res.ok) {
    if (res.status === 401 && path !== '/api/auth/login') onUnauthorized()
    throw new ApiError(res.status, readDetail(data, res.statusText))
  }
  return data as T
}

/** An error as a sentence for the operator (Indonesian). */
export function messageFor(err: unknown): string {
  if (!(err instanceof ApiError)) return 'Terjadi kesalahan. Coba lagi.'
  switch (err.status) {
    case 0:
      return 'Tidak dapat terhubung ke server.'
    case 401:
      return 'Sesi berakhir, silakan masuk lagi.'
    case 403:
      return `Tidak diizinkan: ${err.detail}`
    case 404:
      return 'Data tidak ditemukan.'
    case 409:
      return `Draf sudah berubah, muat ulang. (${err.detail})`
    case 422:
      return err.detail
    case 429:
    case 503:
      return `MAGMA atau server sedang sibuk, coba lagi nanti. (${err.detail})`
    default:
      return `Kesalahan server (${err.status}): ${err.detail}`
  }
}
