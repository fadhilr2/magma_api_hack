import { useQuery } from '@tanstack/react-query'
import type { ReactNode } from 'react'
import { api, messageFor } from '../api/client'
import type { Health as HealthT } from '../api/types'
import { Button, ErrorLine, PageTitle } from '../components/ui'
import { formatTime } from '../lib/format'

const STATUS: Record<HealthT['magma']['status'], [string, string]> = {
  ok: ['Terhubung', 'text-green-700'],
  degraded: ['Terganggu (memakai data cache)', 'text-amber-700'],
  unavailable: ['Tidak tersedia', 'text-red-700'],
  not_configured: ['Kredensial MAGMA belum diatur di server', 'text-red-700'],
}

const JOB_LABEL: Record<string, string> = {
  poll_volcano_levels: 'Tingkat aktivitas gunung api',
  poll_eruptions: 'Laporan erupsi (VEN)',
}

export default function Health() {
  const q = useQuery({ queryKey: ['health'], queryFn: () => api<HealthT>('/api/health'), refetchInterval: 30_000 })
  return (
    <>
      <PageTitle
        icon="pulse"
        aside={
          <Button icon="refresh" onClick={() => q.refetch()} disabled={q.isFetching}>
            {q.isFetching ? 'Memuat…' : 'Muat ulang'}
          </Button>
        }
      >
        Sistem
      </PageTitle>
      {q.isPending && <p className="text-gray-500">Memuat…</p>}
      {q.isError && <ErrorLine>{messageFor(q.error)}</ErrorLine>}
      {q.data && <Body h={q.data} />}
    </>
  )
}

function Body({ h }: { h: HealthT }) {
  const m = h.magma
  const b = m.budget
  const pct = (n: number) => Math.min(100, Math.round((n / b.hard_cap) * 100))
  const jobs = Object.entries(h.watcher.jobs)

  return (
    <div className="space-y-6">
      <div className="grid gap-6 lg:grid-cols-2">
        <Card title="MAGMA">
          <Row k="Status">
            <span className={STATUS[m.status][1]}>{STATUS[m.status][0]}</span>
          </Row>
          <Row k="Token">
            {m.token.present ? 'Tersimpan' : 'Belum ada'}
            {m.token.app_id_expires && <span className="text-gray-500"> · app_id berlaku s.d. {m.token.app_id_expires}</span>}
          </Row>
          <Row k="Login terakhir">{formatTime(m.token.last_login_at)}</Row>
          {m.token.next_login_allowed_at && <Row k="Login berikut boleh">{formatTime(m.token.next_login_allowed_at)}</Row>}
          {m.token.failed_logins_last_hour > 0 && <Row k="Login gagal (1 jam)">{m.token.failed_logins_last_hour}</Row>}
          {m.token.last_error && (
            <Row k="Galat token">
              <span className="text-red-700">{m.token.last_error}</span>
            </Row>
          )}
          <Row k="Berhasil terakhir">{formatTime(m.last_success_at)}</Row>
          {m.last_failure && (
            <Row k="Gagal terakhir">
              <span className="text-amber-700">{m.last_failure}</span>
            </Row>
          )}
          <Row k="Cache">
            {m.cache.entries} entri ({m.cache.expired} kedaluwarsa)
          </Row>
        </Card>

        <Card title={`Kuota harian (${b.utc_day}, UTC)`}>
          <p className="text-2xl font-semibold text-gray-900">
            {b.used_today} <span className="text-base font-normal text-gray-500">dari {b.hard_cap} panggilan</span>
          </p>
          <div className="relative mt-3 h-3 rounded-full bg-gray-200">
            <div className={`h-full rounded-full ${b.used_today >= b.soft_cap ? 'bg-amber-500' : 'bg-sky-600'}`} style={{ width: `${pct(b.used_today)}%` }} />
            <div className="absolute top-[-4px] h-5 w-0.5 bg-gray-700" style={{ left: `${pct(b.soft_cap)}%` }} title={`Batas lunak ${b.soft_cap}`} />
          </div>
          <p className="mt-2 text-xs text-gray-500">
            Garis: batas lunak {b.soft_cap}. Di atasnya pemantauan otomatis berjalan setengah lebih jarang; di atas {b.hard_cap} hanya tindakan operator
            yang memanggil MAGMA.
          </p>
          {b.paused_until && <p className="mt-2 text-sm text-red-700">Dijeda sampai {formatTime(b.paused_until)}.</p>}
        </Card>
      </div>

      <Card title="Pemantau otomatis">
        <Row k="Status">
          {h.watcher.enabled ? (h.watcher.running ? <span className="text-green-700">Berjalan</span> : <span className="text-red-700">Tidak berjalan</span>) : 'Dimatikan'}
        </Row>
        <Row k="Gunung dipantau">{h.watcher.watched_codes.join(', ') || '-'}</Row>
        {jobs.length > 0 ? (
          <div className="mt-3 overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="text-xs text-gray-500">
                <tr>
                  <th className="py-1 pr-3 font-medium">Tugas</th>
                  <th className="py-1 pr-3 font-medium">Terakhir</th>
                  <th className="py-1 pr-3 font-medium">Hasil</th>
                  <th className="py-1 pr-3 font-medium">Kejadian baru</th>
                  <th className="py-1 font-medium">Catatan</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100">
                {jobs.map(([name, j]) => (
                  <tr key={name}>
                    <td className="py-1.5 pr-3">{JOB_LABEL[name] ?? name}</td>
                    <td className="py-1.5 pr-3 whitespace-nowrap">{formatTime(j.last_run_at)}</td>
                    <td className="py-1.5 pr-3">
                      {j.skipped ? <span className="text-gray-500">dilewati</span> : j.ok ? <span className="text-green-700">ok</span> : <span className="text-red-700">gagal</span>}
                    </td>
                    <td className="py-1.5 pr-3">{j.events_created}</td>
                    <td className="py-1.5 text-gray-600">{j.error ?? j.note ?? ''}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <p className="mt-2 text-sm text-gray-500">Belum ada tugas yang berjalan.</p>
        )}
      </Card>

      <Card title="Panggilan MAGMA terakhir">
        {m.recent_calls.length === 0 ? (
          <p className="text-sm text-gray-500">Belum ada panggilan sejak server dimulai.</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="text-xs text-gray-500">
                <tr>
                  <th className="py-1 pr-3 font-medium">Waktu</th>
                  <th className="py-1 pr-3 font-medium">Alamat</th>
                  <th className="py-1 pr-3 font-medium">Status</th>
                  <th className="py-1 font-medium">Durasi</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100">
                {m.recent_calls.map((c, i) => (
                  <tr key={i}>
                    <td className="py-1.5 pr-3 whitespace-nowrap">{formatTime(c.at)}</td>
                    <td className="py-1.5 pr-3 font-mono text-xs break-all">{c.path}</td>
                    <td className={`py-1.5 pr-3 ${callColor(c.status)}`}>{String(c.status)}</td>
                    <td className="py-1.5 whitespace-nowrap">{c.duration_ms} ms</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>
    </div>
  )
}

function callColor(status: number | string): string {
  if (status === 'cache') return 'text-gray-500'
  if (typeof status === 'number') return status < 400 ? 'text-green-700' : 'text-red-700'
  return 'text-amber-700' // stale, error:<kind>
}

function Card({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section className="rounded-lg border border-gray-200 bg-white p-4">
      <h2 className="mb-3 font-semibold text-gray-900">{title}</h2>
      {children}
    </section>
  )
}

function Row({ k, children }: { k: string; children: ReactNode }) {
  return (
    <div className="grid grid-cols-[10rem_1fr] gap-3 py-1 text-sm">
      <span className="text-gray-500">{k}</span>
      <span className="min-w-0 break-words">{children}</span>
    </div>
  )
}
