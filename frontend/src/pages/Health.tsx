import { useQuery } from '@tanstack/react-query'
import { api, messageFor } from '../api/client'
import type { Health as HealthT } from '../api/types'
import { ErrorLine, PageTitle } from '../components/ui'

const STATUS: Record<HealthT['magma']['status'], [string, string]> = {
  ok: ['Terhubung', 'text-green-700'],
  degraded: ['Terganggu (data cache)', 'text-amber-700'],
  unavailable: ['Tidak tersedia', 'text-red-700'],
  not_configured: ['Kredensial belum diisi', 'text-red-700'],
}

/** Short summary for now; FE4 adds watcher jobs and details. */
export default function Health() {
  const q = useQuery({ queryKey: ['health'], queryFn: () => api<HealthT>('/api/health'), refetchInterval: 30_000 })
  return (
    <>
      <PageTitle>Sistem</PageTitle>
      {q.isPending && <p className="text-gray-500">Memuat…</p>}
      {q.isError && <ErrorLine>{messageFor(q.error)}</ErrorLine>}
      {q.data && (
        <dl className="grid max-w-xl grid-cols-[10rem_1fr] gap-x-4 gap-y-2 rounded-lg border border-gray-200 bg-white p-4 text-sm">
          <dt className="text-gray-500">MAGMA</dt>
          <dd className={STATUS[q.data.magma.status][1]}>{STATUS[q.data.magma.status][0]}</dd>
          <dt className="text-gray-500">Kuota hari ini</dt>
          <dd>
            {q.data.magma.budget.used_today} dari {q.data.magma.budget.hard_cap} panggilan
          </dd>
          <dt className="text-gray-500">Gunung dipantau</dt>
          <dd>{q.data.watcher.watched_codes.join(', ') || '-'}</dd>
          <dt className="text-gray-500">Pemantau otomatis</dt>
          <dd>{q.data.watcher.running ? 'Berjalan' : 'Tidak berjalan'}</dd>
        </dl>
      )}
    </>
  )
}
