import { type FormEvent, useState } from 'react'
import { Navigate, useLocation, useNavigate } from 'react-router'
import { ApiError, messageFor } from '../api/client'
import { useLogin, useMe } from '../auth/session'
import { Button, ErrorLine } from '../components/ui'

export default function Login() {
  const me = useMe()
  const login = useLogin()
  const navigate = useNavigate()
  const from = (useLocation().state as { from?: string } | null)?.from ?? '/'
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')

  if (me.data) return <Navigate to={from} replace />

  function submit(e: FormEvent) {
    e.preventDefault()
    login.mutate({ username, password }, { onSuccess: () => navigate(from, { replace: true }) })
  }

  const error = login.error
    ? login.error instanceof ApiError && login.error.status === 401
      ? 'Nama pengguna atau kata sandi salah.'
      : messageFor(login.error)
    : null

  return (
    <main className="flex min-h-screen items-center justify-center bg-gray-50 px-4">
      <form onSubmit={submit} className="w-full max-w-sm space-y-4 rounded-lg border border-gray-200 bg-white p-6 shadow-sm">
        <div>
          <h1 className="text-xl font-semibold text-gray-900">Relay Peringatan</h1>
          <p className="text-sm text-gray-500">Konsol Pusdalops BPBD: data dari MAGMA Indonesia (PVMBG).</p>
        </div>
        <label className="block text-sm">
          <span className="text-gray-700">Nama pengguna</span>
          <input
            id="username"
            autoComplete="username"
            required
            value={username}
            onChange={(e) => setUsername(e.target.value)}
            className="mt-1 block w-full rounded-md border border-gray-300 px-3 py-2 text-base focus:border-sky-600 focus:outline-none"
          />
        </label>
        <label className="block text-sm">
          <span className="text-gray-700">Kata sandi</span>
          <input
            id="password"
            type="password"
            autoComplete="current-password"
            required
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            className="mt-1 block w-full rounded-md border border-gray-300 px-3 py-2 text-base focus:border-sky-600 focus:outline-none"
          />
        </label>
        {error && <ErrorLine>{error}</ErrorLine>}
        <Button type="submit" variant="primary" className="w-full" disabled={login.isPending}>
          {login.isPending ? 'Masuk…' : 'Masuk'}
        </Button>
      </form>
    </main>
  )
}
