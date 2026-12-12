import type { ReactNode } from 'react'
import { Navigate, useLocation } from 'react-router'
import { messageFor } from '../api/client'
import type { Role } from '../api/types'
import { useMe } from './session'

/** Renders children for a logged-in user; otherwise sends them to /login (and back after). */
export function RequireAuth({ children }: { children: ReactNode }) {
  const me = useMe()
  const location = useLocation()
  if (me.isPending) return <p className="p-6 text-gray-500">Memuat…</p>
  if (me.isError) return <p className="p-6 text-red-700">{messageFor(me.error)}</p>
  if (!me.data) return <Navigate to="/login" replace state={{ from: location.pathname }} />
  return children
}

/** Renders children only for the given role; others go to the start page. */
export function RequireRole({ role, children }: { role: Role; children: ReactNode }) {
  const me = useMe()
  if (me.data?.role !== role) return <Navigate to="/" replace />
  return children
}
