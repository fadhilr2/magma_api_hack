// Area, MAGMA reference lists and village posts (backend routes_config.py, routes_villages.py).
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { api } from './client'
import type { Area, Region, Village, VillageFields, Volcano } from './types'

const DAY = 24 * 60 * 60_000

export function useArea() {
  return useQuery({ queryKey: ['area'], queryFn: () => api<Area>('/api/config/area') })
}

export function useProvinces(enabled = true) {
  return useQuery({ queryKey: ['provinces'], queryFn: () => api<Region[]>('/api/ref/provinces'), staleTime: DAY, enabled })
}

export function useCities(provinceId: string | null) {
  return useQuery({
    queryKey: ['cities', provinceId],
    queryFn: () => api<Region[]>(`/api/ref/provinces/${provinceId}/cities`),
    enabled: !!provinceId,
    staleTime: DAY,
  })
}

/** Kecamatan of a regency or city (MAGMA has no desa list). */
export function useDistricts(cityId: string | null) {
  return useQuery({
    queryKey: ['districts', cityId],
    queryFn: () => api<Region[]>(`/api/ref/cities/${cityId}/districts`),
    enabled: !!cityId,
    staleTime: DAY,
  })
}

export function useVolcanoes() {
  return useQuery({ queryKey: ['volcanoes'], queryFn: () => api<Volcano[]>('/api/ref/volcanoes'), staleTime: 60 * 60_000 })
}

export type AreaInput = { province_id: string; city_id: string; volcano_codes: string[]; eq_radius_km: number; pusdalops_contact: string }

export function useSaveArea() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (body: AreaInput) => api<Area>('/api/config/area', { method: 'PUT', body }),
    onSuccess: (area) => {
      qc.setQueryData(['area'], area)
      qc.invalidateQueries({ queryKey: ['health'] }) // watched codes
    },
  })
}

export function useVillages(includeInactive: boolean) {
  return useQuery({
    queryKey: ['villages', includeInactive],
    queryFn: () => api<Village[]>(`/api/villages${includeInactive ? '?include_inactive=true' : ''}`),
  })
}

export type VillageAction =
  | { type: 'create'; fields: VillageFields }
  | { type: 'update'; id: number; fields: Partial<VillageFields> }
  | { type: 'refresh'; id: number }
  | { type: 'deactivate'; id: number }

/** Every village change; the answer (with `warnings`) is returned to the caller. */
export function useVillageAction() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (a: VillageAction): Promise<Village> => {
      switch (a.type) {
        case 'create':
          return api('/api/villages', { method: 'POST', body: a.fields })
        case 'update':
          return api(`/api/villages/${a.id}`, { method: 'PUT', body: a.fields })
        case 'refresh':
          return api(`/api/villages/${a.id}/refresh-zones`, { method: 'POST' })
        case 'deactivate':
          return api(`/api/villages/${a.id}`, { method: 'DELETE' })
      }
    },
    onSuccess: () => qc.invalidateQueries({ queryKey: ['villages'] }),
  })
}
