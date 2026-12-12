import { NavLink, Outlet, useLocation, useNavigate } from 'react-router'
import { useDemo, useDemoLogin, useLogout, useMe } from '../auth/session'
import ErrorBoundary from '../components/ErrorBoundary'
import { Button } from '../components/ui'

const NAV = {
  operator: [
    { to: '/', label: 'Kotak masuk' },
    { to: '/simulation', label: 'Simulasi' },
    { to: '/villages', label: 'Desa' },
    { to: '/area', label: 'Wilayah' },
    { to: '/health', label: 'Sistem' },
  ],
  coordinator: [
    { to: '/', label: 'Persetujuan' },
    { to: '/villages', label: 'Desa' },
    { to: '/area', label: 'Wilayah' },
    { to: '/health', label: 'Sistem' },
  ],
}

const ROLE_LABEL = { operator: 'Operator', coordinator: 'Koordinator' }

export default function Layout() {
  const me = useMe().data!
  const logout = useLogout()
  const demo = useDemo()
  const switchRole = useDemoLogin()
  const navigate = useNavigate()
  const { pathname } = useLocation()
  const other = me.role === 'operator' ? 'coordinator' : 'operator'

  function doSwitch() {
    // Stay on a draft (submit as operator → approve as koordinator); leave pages the other role can't open.
    const keep = pathname.startsWith('/drafts/') || NAV[other].some((n) => n.to === pathname)
    switchRole.mutate(other, { onSuccess: () => !keep && navigate('/') })
  }

  return (
    <div className="min-h-screen bg-gray-50 text-gray-900">
      <header className="border-b border-gray-200 bg-white">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center gap-x-6 gap-y-2 px-4 py-3">
          <span className="font-semibold">Relay Peringatan</span>
          <nav className="flex flex-wrap gap-1 text-sm">
            {NAV[me.role].map((n) => (
              <NavLink
                key={n.to}
                to={n.to}
                end={n.to === '/'}
                className={({ isActive }) =>
                  `rounded-md px-3 py-2 ${isActive ? 'bg-sky-50 font-medium text-sky-800' : 'text-gray-600 hover:bg-gray-100'}`
                }
              >
                {n.label}
              </NavLink>
            ))}
          </nav>
          <div className="ml-auto flex items-center gap-3 text-sm">
            <span>
              {me.display_name}{' '}
              <span className="rounded bg-gray-100 px-1.5 py-0.5 text-xs text-gray-600">{ROLE_LABEL[me.role]}</span>
            </span>
            {demo.data?.enabled && (
              <Button onClick={doSwitch} disabled={switchRole.isPending} title="Mode demo">
                {switchRole.isPending ? 'Berganti…' : `Ganti ke ${ROLE_LABEL[other]}`}
              </Button>
            )}
            <Button onClick={() => logout.mutate(undefined, { onSettled: () => navigate('/login') })} disabled={logout.isPending}>
              Keluar
            </Button>
          </div>
        </div>
      </header>
      <main className="mx-auto max-w-6xl px-4 py-6">
        <ErrorBoundary key={pathname}>
          <Outlet />
        </ErrorBoundary>
      </main>
    </div>
  )
}
