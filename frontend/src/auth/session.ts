import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { ApiError, api } from '../api/client'
import type { User } from '../api/types'

export const ME_KEY = ['me'] as const

/** The logged-in user, or null when not logged in (a 401 is not an error here). */
export function useMe() {
  return useQuery({
    queryKey: ME_KEY,
    queryFn: async (): Promise<User | null> => {
      try {
        return await api<User>('/api/auth/me')
      } catch (e) {
        if (e instanceof ApiError && e.status === 401) return null
        throw e
      }
    },
    staleTime: 5 * 60_000,
    retry: false,
  })
}

export function useLogin() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (body: { username: string; password: string }) =>
      api<User>('/api/auth/login', { method: 'POST', body }),
    onSuccess: (user) => {
      qc.clear() // nothing from a previous user's session survives
      qc.setQueryData(ME_KEY, user)
    },
  })
}

/** Whether the server offers one-click demo login (DEMO_LOGIN=true). */
export function useDemo() {
  return useQuery({
    queryKey: ['demo'],
    queryFn: () => api<{ enabled: boolean }>('/api/auth/demo'),
    staleTime: Infinity,
    retry: false,
  })
}

/** Demo only: log in as a role's seeded account; also the header's role switch. */
export function useDemoLogin() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (role: User['role']) => api<User>('/api/auth/demo-login', { method: 'POST', body: { role } }),
    onSuccess: (user) => {
      qc.clear() // the other role's data (inbox, drafts) is not reused
      qc.setQueryData(ME_KEY, user)
      qc.setQueryData(['demo'], { enabled: true })
    },
  })
}

export function useLogout() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: () => api<void>('/api/auth/logout', { method: 'POST' }),
    onSettled: () => {
      qc.clear()
      qc.setQueryData(ME_KEY, null)
    },
  })
}
