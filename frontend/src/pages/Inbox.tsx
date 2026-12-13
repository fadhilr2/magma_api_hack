import { useState } from 'react'
import { Link } from 'react-router'
import { messageFor } from '../api/client'
import { useDrafts } from '../api/drafts'
import type { DraftSummary, Status } from '../api/types'
import { useMe } from '../auth/session'
import { StatusBadge } from '../components/draft'
import { STATUS_LABEL, formatTime } from '../lib/format'
import { ErrorLine, PageTitle, SimBadge } from '../components/ui'

type Tab = { key: string; label: string; statuses: Status[] | null }

const ACTION: Tab = { key: 'action', label: 'Perlu tindakan', statuses: ['draft', 'returned', 'approved'] }
const QUEUE: Tab = { key: 'queue', label: STATUS_LABEL.submitted, statuses: ['submitted'] }
const OTHERS: Tab[] = [
  { key: 'draft', label: STATUS_LABEL.draft, statuses: ['draft'] },
  { key: 'returned', label: STATUS_LABEL.returned, statuses: ['returned'] },
  { key: 'approved', label: STATUS_LABEL.approved, statuses: ['approved'] },
  { key: 'sent', label: STATUS_LABEL.sent, statuses: ['sent'] },
  { key: 'all', label: 'Semua', statuses: null },
]

export default function Inbox() {
  const role = useMe().data!.role
  const tabs = role === 'operator' ? [ACTION, QUEUE, ...OTHERS.filter((t) => t.key !== 'draft' && t.key !== 'returned')] : [QUEUE, ...OTHERS]
  const [tabKey, setTabKey] = useState(tabs[0].key)
  const [hideSim, setHideSim] = useState(false)
  const drafts = useDrafts()
  const tab = tabs.find((t) => t.key === tabKey) ?? tabs[0]

  const count = (t: Tab) => (drafts.data ?? []).filter((d) => !t.statuses || t.statuses.includes(d.status)).length
  const rows = (drafts.data ?? []).filter(
    (d) => (!tab.statuses || tab.statuses.includes(d.status)) && !(hideSim && d.simulated),
  )

  return (
    <>
      <PageTitle icon={role === 'operator' ? 'inbox' : 'approve'}>{role === 'operator' ? 'Kotak masuk' : 'Persetujuan'}</PageTitle>
      <div className="mb-4 flex flex-wrap items-center gap-2">
        {tabs.map((t) => (
          <button
            key={t.key}
            type="button"
            onClick={() => setTabKey(t.key)}
            className={`rounded-full px-3 py-1.5 text-sm ${t.key === tab.key ? 'bg-sky-700 text-white' : 'bg-white text-gray-700 ring-1 ring-gray-300 hover:bg-gray-50'}`}
          >
            {t.label} <span className="opacity-70">({count(t)})</span>
          </button>
        ))}
        <label className="ml-auto flex items-center gap-2 text-sm text-gray-700">
          <input type="checkbox" checked={hideSim} onChange={(e) => setHideSim(e.target.checked)} />
          Sembunyikan simulasi
        </label>
      </div>

      {drafts.isPending && <p className="text-gray-500">Memuat…</p>}
      {drafts.isError && <ErrorLine>{messageFor(drafts.error)}</ErrorLine>}
      {drafts.data && rows.length === 0 && (
        <p className="rounded-lg border border-dashed border-gray-300 bg-white p-6 text-center text-gray-500">
          {tab.key === 'action' ? (
            <>
              Tidak ada draf yang perlu ditangani. Untuk latihan, buka <Link to="/simulation" className="text-sky-700 underline">Simulasi</Link>.
            </>
          ) : tab.key === 'queue' ? (
            'Tidak ada draf yang menunggu persetujuan.'
          ) : (
            'Tidak ada draf.'
          )}
        </p>
      )}
      {rows.length > 0 && (
        <ul className="divide-y divide-gray-200 overflow-hidden rounded-lg border border-gray-200 bg-white">
          {rows.map((d) => (
            <Row key={d.id} d={d} />
          ))}
        </ul>
      )}
    </>
  )
}

function Row({ d }: { d: DraftSummary }) {
  return (
    <li>
      <Link to={`/drafts/${d.id}`} className="flex flex-wrap items-center gap-x-4 gap-y-1 px-4 py-3 hover:bg-gray-50">
        <div className="min-w-0 flex-1">
          <div className="flex flex-wrap items-center gap-2">
            {d.simulated && <SimBadge />}
            <span className="font-medium text-gray-900">{d.title ?? `Draf #${d.id}`}</span>
          </div>
          <div className="mt-0.5 flex flex-wrap gap-x-3 text-sm text-gray-500">
            {d.level_label && <span>{d.level_label}</span>}
            {d.attached_eruptions > 0 && <span>+{d.attached_eruptions} erupsi</span>}
            {d.new_data && <span className="font-medium text-amber-700">Data baru</span>}
            <span>#{d.id} · versi {d.version}</span>
          </div>
        </div>
        <StatusBadge status={d.status} />
        <span className="w-36 text-right text-sm text-gray-500">{formatTime(d.updated_at)}</span>
      </Link>
    </li>
  )
}
