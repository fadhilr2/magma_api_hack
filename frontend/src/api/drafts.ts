import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { ApiError, api } from './client'
import type { DraftDetail, DraftSummary, Editable } from './types'

export function useDrafts() {
  return useQuery({
    queryKey: ['drafts'],
    queryFn: () => api<DraftSummary[]>('/api/drafts?limit=200'),
    refetchInterval: 30_000,
  })
}

export function useDraft(id: number) {
  return useQuery({
    queryKey: ['draft', id],
    queryFn: () => api<DraftDetail>(`/api/drafts/${id}`),
    refetchInterval: 30_000,
  })
}

export type DraftAction =
  | { type: 'edit'; version: number; editable: Partial<Editable> }
  | { type: 'submit' }
  | { type: 'approve'; version: number }
  | { type: 'return'; note: string }
  | { type: 'send' }
  | { type: 'rebuild' }

function call(id: number, a: DraftAction): Promise<DraftDetail> {
  const base = `/api/drafts/${id}`
  switch (a.type) {
    case 'edit':
      return api(base, { method: 'PATCH', body: { version: a.version, editable: a.editable } })
    case 'approve':
      return api(`${base}/approve`, { method: 'POST', body: { version: a.version } })
    case 'return':
      return api(`${base}/return`, { method: 'POST', body: { note: a.note } })
    default:
      return api(`${base}/${a.type}`, { method: 'POST' })
  }
}

/** Every workflow step; the server answers with the new draft, which replaces the cached one. */
export function useDraftAction(id: number) {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (a: DraftAction) => call(id, a),
    onSuccess: (detail) => {
      qc.setQueryData(['draft', id], detail)
      qc.invalidateQueries({ queryKey: ['drafts'] })
    },
    onError: (err) => {
      // Someone else changed it (or its status moved on): show the current state.
      if (err instanceof ApiError && err.status === 409) qc.invalidateQueries({ queryKey: ['draft', id] })
    },
  })
}
