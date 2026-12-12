import { useMutation, useQuery } from '@tanstack/react-query'
import { useState } from 'react'
import { useNavigate } from 'react-router'
import { api, messageFor } from '../api/client'
import type { Area, Candidate, Volcano } from '../api/types'
import { Button, ErrorLine, PageTitle } from '../components/ui'

const LEVEL = ['', 'I (Normal)', 'II (Waspada)', 'III (Siaga)', 'IV (Awas)']

export default function Simulation() {
  const navigate = useNavigate()
  const area = useQuery({ queryKey: ['area'], queryFn: () => api<Area>('/api/config/area') })
  const volcanoes = useQuery({ queryKey: ['volcanoes'], queryFn: () => api<Volcano[]>('/api/ref/volcanoes'), staleTime: 60 * 60_000 })
  const [picked, setPicked] = useState<string | null>(null)
  const code = picked ?? area.data?.volcano_codes[0] ?? ''

  // A MAGMA call: only when asked ("Muat kejadian"), not on every pick.
  const [loadedCode, setLoadedCode] = useState<string | null>(null)
  const candidates = useQuery({
    queryKey: ['candidates', loadedCode],
    queryFn: () => api<Candidate[]>(`/api/simulation/candidates?code=${loadedCode}`),
    enabled: !!loadedCode,
    staleTime: 5 * 60_000,
  })

  const replay = useMutation({
    mutationFn: (c: Candidate) =>
      api<{ draft_id: number | null }>('/api/simulation', {
        method: 'POST',
        body: c.kind === 'eruption' ? { kind: c.kind, code: c.code, ven_id: c.ven_id } : { kind: c.kind, code: c.code },
      }),
    onSuccess: (r) => r.draft_id && navigate(`/drafts/${r.draft_id}`),
  })

  const watched = new Set(area.data?.volcano_codes ?? [])
  const sorted = [...(volcanoes.data ?? [])].sort(
    (a, b) => Number(watched.has(b.code)) - Number(watched.has(a.code)) || a.name.localeCompare(b.name),
  )
  const levels = (candidates.data ?? []).filter((c) => c.kind === 'level_change')
  const eruptions = (candidates.data ?? []).filter((c) => c.kind === 'eruption')

  return (
    <>
      <PageTitle>Simulasi</PageTitle>
      <p className="mb-4 max-w-2xl text-sm text-gray-600">
        Putar ulang kejadian MAGMA yang sudah lewat untuk latihan atau demo. Hasilnya draf berlabel <b>SIMULASI</b> yang
        melewati alur yang sama (ajukan, setujui, kirim) dan tidak pernah terkirim otomatis.
      </p>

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
                {v.name} ({v.code}) · Level {LEVEL[v.level ?? 0] ?? v.level}
                {watched.has(v.code) ? ' · dipantau' : ''}
              </option>
            ))}
          </select>
        </label>
        <Button variant="primary" disabled={!code || candidates.isFetching} onClick={() => setLoadedCode(code)}>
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
                <Button onClick={() => replay.mutate(c)} disabled={replay.isPending}>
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
