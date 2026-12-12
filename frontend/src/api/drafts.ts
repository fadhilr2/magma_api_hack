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

/**
 * Drafts keep the locked shape of the phase that created them: one made before
 * villages existed (backend Phase 6) has no `villages`. Fill the lists the
 * console reads, so an old draft still opens.
 */
function normalise(d: DraftDetail): DraftDetail {
  const locked = d.locked ?? ({} as DraftDetail['locked'])
  const editable = d.editable ?? ({} as DraftDetail['editable'])
  return {
    ...d,
    log: d.log ?? [],
    locked: {
      ...locked,
      notes: locked.notes ?? [],
      villages: locked.villages ?? [],
      attached_eruptions: locked.attached_eruptions ?? [],
      level_tasks: locked.level_tasks ?? null,
    },
    editable: {
      pusdalops_contact: editable.pusdalops_contact ?? '',
      notes: editable.notes ?? '',
      village_notes: editable.village_notes ?? {},
      selected_village_ids: editable.selected_village_ids ?? [],
    },
  }
}

export function useDraft(id: number) {
  return useQuery({
    queryKey: ['draft', id],
    queryFn: () => api<DraftDetail>(`/api/drafts/${id}`).then(normalise),
    refetchInterval: 30_000,
    enabled: Number.isInteger(id) && id > 0,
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
    mutationFn: (a: DraftAction) => call(id, a).then(normalise),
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
