import { useMutation, useQuery } from '@tanstack/react-query'
import { useState } from 'react'
import { useNavigate } from 'react-router'
import { api, messageFor } from '../api/client'
import { useArea, useVolcanoes } from '../api/setup'
import type { Candidate, FollowUpCandidate } from '../api/types'
import { Button, ErrorLine, PageTitle } from '../components/ui'
import { LEVEL_TERM } from '../lib/format'

type Tab = 'volcano' | 'ground_movement' | 'earthquake'
const TABS: { id: Tab; label: string }[] = [
  { id: 'volcano', label: 'Gunung api' },
  { id: 'ground_movement', label: 'Gerakan tanah' },
  { id: 'earthquake', label: 'Gempa bumi' },
]

export default function Simulation() {
  const [tab, setTab] = useState<Tab>('volcano')
  return (
    <>
      <PageTitle icon="replay">Simulasi</PageTitle>
      <p className="mb-4 max-w-2xl text-sm text-gray-600">
        Putar ulang kejadian MAGMA yang sudah lewat untuk latihan atau demo. Hasilnya draf berlabel <b>SIMULASI</b> yang
        melewati alur yang sama (ajukan, setujui, kirim) dan tidak pernah terkirim otomatis.
      </p>
      <div className="mb-4 flex gap-1 border-b border-gray-200">
        {TABS.map((t) => (
          <button
            key={t.id}
            onClick={() => setTab(t.id)}
            className={`-mb-px border-b-2 px-3 py-2 text-sm ${tab === t.id ? 'border-sky-700 font-medium text-sky-700' : 'border-transparent text-gray-600 hover:text-gray-900'}`}
          >
            {t.label}
          </button>
        ))}
      </div>
      {tab === 'volcano' ? <VolcanoSimulation /> : <FollowUpSimulation hazard={tab} key={tab} />}
    </>
  )
}

function useReplay<T>(body: (c: T) => object) {
  const navigate = useNavigate()
  return useMutation({
    mutationFn: (c: T) => api<{ draft_id: number | null }>('/api/simulation', { method: 'POST', body: body(c) }),
    onSuccess: (r) => r.draft_id && navigate(`/drafts/${r.draft_id}`),
  })
}

function FollowUpSimulation({ hazard }: { hazard: 'ground_movement' | 'earthquake' }) {
  const [all, setAll] = useState(false)
  const [loaded, setLoaded] = useState<string | null>(null)
  const query = hazard === 'ground_movement' ? `hazard=ground_movement&scope=${all ? 'all' : 'area'}` : 'hazard=earthquake'
  const candidates = useQuery({
    queryKey: ['candidates', loaded],
    queryFn: () => api<FollowUpCandidate[]>(`/api/simulation/candidates?${loaded}`),
    enabled: !!loaded,
    staleTime: 5 * 60_000,
  })
  const replay = useReplay((c: FollowUpCandidate) => ({ kind: c.kind, source_id: c.source_id }))

  return (
    <>
      <div className="mb-6 flex flex-wrap items-center gap-3 rounded-lg border border-gray-200 bg-white p-4 text-sm">
        <span className="text-gray-700">
          {hazard === 'ground_movement'
            ? 'Laporan tanggapan gerakan tanah PVMBG, 60 hari terakhir.'
            : 'Kajian gempa bumi PVMBG, 60 hari terakhir, dengan jarak ke desa terdekat.'}
        </span>
        {hazard === 'ground_movement' && (
          <label className="flex items-center gap-2">
            <input type="checkbox" checked={all} onChange={(e) => setAll(e.target.checked)} />
            Seluruh Indonesia (bukan hanya wilayah ini)
          </label>
        )}
        <Button variant="primary" icon="search" className="ml-auto" disabled={candidates.isFetching} onClick={() => setLoaded(query)}>
          {candidates.isFetching ? 'Memuat…' : 'Muat kejadian'}
        </Button>
      </div>
      {candidates.isError && <ErrorLine>{messageFor(candidates.error)}</ErrorLine>}
      {replay.isError && <ErrorLine>{messageFor(replay.error)}</ErrorLine>}
      {candidates.data &&
        (candidates.data.length === 0 ? (
          <p className="text-sm text-gray-500">
            Tidak ada laporan dalam 60 hari.{hazard === 'ground_movement' && !all && ' Coba centang "Seluruh Indonesia".'}
          </p>
        ) : (
          <ul className="divide-y divide-gray-200 rounded-lg border border-gray-200 bg-white">
            {candidates.data.map((c) => (
              <li key={c.source_id} className="flex flex-wrap items-center gap-3 px-4 py-3">
                <div className="min-w-0 flex-1">
                  <div className="text-gray-900">{c.label}</div>
                  <div className="text-sm text-gray-500">
                    {[c.occurred && `${c.occurred} ${c.time_zone ?? ''}`.trim(), c.place].filter(Boolean).join(' · ')}
                  </div>
                  {c.kind === 'earthquake' && (
                    <div className="mt-1 flex flex-wrap gap-2 text-xs">
                      {c.magnitude != null && <span className="rounded bg-gray-100 px-2 py-0.5">M {c.magnitude}</span>}
                      {c.distance_km != null ? (
                        <span className={`rounded px-2 py-0.5 ${c.in_radius ? 'bg-amber-100 text-amber-900' : 'bg-gray-100 text-gray-600'}`}>
                          {c.distance_km} km dari {c.nearest_village}
                          {c.in_radius ? ' · dalam radius' : ''}
                        </span>
                      ) : (
                        <span className="rounded bg-gray-100 px-2 py-0.5 text-gray-600">belum ada desa aktif</span>
                      )}
                      {c.tsunami_potential && <span className="rounded bg-red-100 px-2 py-0.5 text-red-800">berpotensi tsunami</span>}
                    </div>
                  )}
                </div>
                <Button icon="replay" onClick={() => replay.mutate(c)} disabled={replay.isPending}>
                  {replay.isPending && replay.variables === c ? 'Memutar…' : 'Putar ulang'}
                </Button>
              </li>
            ))}
          </ul>
        ))}
    </>
  )
}

function VolcanoSimulation() {
  const area = useArea()
  const volcanoes = useVolcanoes()
  const [picked, setPicked] = useState<string | null>(null)
  const code = picked ?? area.data?.volcano_codes[0] ?? ''

  // A MAGMA call: only when asked ("Muat kejadian"), not on every pick.
  const [loadedCode, setLoadedCode] = useState<string | null>(null)
  const candidates = useQuery({
    queryKey: ['candidates', 'volcano', loadedCode],
    queryFn: () => api<Candidate[]>(`/api/simulation/candidates?code=${loadedCode}`),
    enabled: !!loadedCode,
    staleTime: 5 * 60_000,
  })

  const replay = useReplay((c: Candidate) =>
    c.kind === 'eruption' ? { kind: c.kind, code: c.code, source_id: c.ven_id } : { kind: c.kind, code: c.code },
  )

  const watched = new Set(area.data?.volcano_codes ?? [])
  const sorted = [...(volcanoes.data ?? [])].sort(
    (a, b) => Number(watched.has(b.code)) - Number(watched.has(a.code)) || a.name.localeCompare(b.name),
  )
  const levels = (candidates.data ?? []).filter((c) => c.kind === 'level_change')
  const eruptions = (candidates.data ?? []).filter((c) => c.kind === 'eruption')

  return (
    <>
      <div className="mb-6 flex flex-wrap items-end gap-3 rounded-lg border border-gray-200 bg-white p-4">
        <label className="text-sm">
          <span className="block text-gray-700">Gunung api</span>
          <select
            value={code}
            onChange={(e) => setPicked(e.target.value)}
            className="mt-1 block min-w-64 rounded-md border border-gray-300 px-3 py-2"
            disabled={!volcanoes.data}
          >
            {!volcanoes.data && <option>{volcanoes.isError ? 'Daftar tidak tersedia' : 'Memuat…'}</option>}
            {sorted.map((v) => (
              <option key={v.code} value={v.code}>
                {v.name} ({v.code}) · {LEVEL_TERM[v.level ?? 0] ?? '-'}
                {watched.has(v.code) ? ' · dipantau' : ''}
              </option>
            ))}
          </select>
        </label>
        <Button variant="primary" icon="search" disabled={!code || candidates.isFetching} onClick={() => setLoadedCode(code)}>
          {candidates.isFetching ? 'Memuat…' : 'Muat kejadian'}
        </Button>
      </div>
      {volcanoes.isError && <ErrorLine>{messageFor(volcanoes.error)}</ErrorLine>}
      {candidates.isError && <ErrorLine>{messageFor(candidates.error)}</ErrorLine>}
      {replay.isError && <ErrorLine>{messageFor(replay.error)}</ErrorLine>}

      {candidates.data && (
        <div className="space-y-6">
          <Group title="Perubahan level" empty="Tidak ada data level." items={levels} replay={replay} />
          <Group title="Erupsi 30 hari terakhir" empty="Tidak ada laporan erupsi dalam 30 hari." items={eruptions} replay={replay} />
        </div>
      )}
    </>
  )
}

function Group({
  title,
  empty,
  items,
  replay,
}: {
  title: string
  empty: string
  items: Candidate[]
  replay: { mutate: (c: Candidate) => void; isPending: boolean; variables?: Candidate }
}) {
  return (
    <section>
      <h2 className="mb-2 font-semibold text-gray-900">{title}</h2>
      {items.length === 0 ? (
        <p className="text-sm text-gray-500">{empty}</p>
      ) : (
        <ul className="divide-y divide-gray-200 rounded-lg border border-gray-200 bg-white">
          {items.map((c) => {
            const busy = replay.isPending && replay.variables === c
            return (
              <li key={c.kind === 'eruption' ? c.ven_id : c.code} className="flex flex-wrap items-center gap-3 px-4 py-3">
                <div className="min-w-0 flex-1">
                  <div className="text-gray-900">{c.label}</div>
                  <div className="text-sm text-gray-500">
                    {c.level_label}
                    {c.kind === 'eruption' ? ` · ${c.occurred}` : c.since ? ` · sejak ${c.since}` : ''}
                  </div>
                </div>
                <Button icon="replay" onClick={() => replay.mutate(c)} disabled={replay.isPending}>
                  {busy ? 'Memutar…' : 'Putar ulang'}
                </Button>
              </li>
            )
          })}
        </ul>
      )}
    </section>
  )
}
