import { messageFor } from '../../api/client'
import { useReceipts } from '../../api/drafts'
import type { LogEntry, VillageSection } from '../../api/types'
import CopyButton from '../../components/CopyButton'
import { ErrorLine } from '../../components/ui'
import { formatTime } from '../../lib/format'
import ReceiptLoop from './ReceiptLoop'

const linkBtn =
  'inline-flex min-h-10 items-center rounded-md border border-gray-300 bg-white px-4 text-sm font-medium text-gray-800 hover:bg-gray-50'

export default function ReceiptsTab({ id, villages, log }: { id: number; villages: VillageSection[]; log: LogEntry[] }) {
  const q = useReceipts(id, true)
  if (q.isPending) return <p className="text-gray-500">Memuat…</p>
  if (q.isError) return <ErrorLine>{messageFor(q.error)}</ErrorLine>
  const r = q.data
  const contact = new Map(villages.map((v) => [v.id, v.contact_label]))
  const pct = r.total ? Math.round((r.confirmed / r.total) * 100) : 0

  return (
    <div className="space-y-4">
      <div className="rounded-lg border border-gray-200 bg-white p-4">
        <p className="text-lg">
          <b>
            {r.confirmed} dari {r.total} desa
          </b>{' '}
          sudah konfirmasi <span className="text-sm text-gray-500" title="Pratinjau tautan di WhatsApp juga bisa tercatat sebagai dibuka">· {r.opened} tautan tercatat dibuka</span>
        </p>
        <div className="mt-2 h-2 overflow-hidden rounded-full bg-gray-200" role="progressbar" aria-valuenow={pct} aria-valuemin={0} aria-valuemax={100}>
          <div className="h-full bg-green-600" style={{ width: `${pct}%` }} />
        </div>
        <p className="mt-2 text-xs text-gray-500">
          Dikirim {formatTime(r.sent_at)}. Diperbarui otomatis tiap 15 detik. Desa yang belum konfirmasi perlu dihubungi lewat telepon.
        </p>
      </div>

      <ReceiptLoop log={log} r={r} now={q.dataUpdatedAt} />

      <ul className="divide-y divide-gray-200 rounded-lg border border-gray-200 bg-white">
        {r.villages.map((v) => (
          <li key={v.village_id} className="flex flex-wrap items-center gap-3 px-4 py-3">
            <div className="min-w-0 flex-1">
              <div className="font-medium text-gray-900">{v.name}</div>
              <div className="text-sm">
                {v.confirmed_at ? (
                  <span className="text-green-700">Dikonfirmasi {formatTime(v.confirmed_at)}</span>
                ) : v.opened_at ? (
                  <span className="text-amber-700">Dibuka {formatTime(v.opened_at)}, belum konfirmasi</span>
                ) : (
                  <span className="text-gray-500">Belum dibuka</span>
                )}
                {!v.confirmed_at && <span className="text-gray-500"> · {v.minutes_since_sent} menit sejak kirim</span>}
                {!v.confirmed_at && contact.get(v.village_id) && <span className="text-gray-500"> · {contact.get(v.village_id)}</span>}
              </div>
              {v.confirmer_note && <div className="text-sm text-gray-700">“{v.confirmer_note}”</div>}
            </div>
            <CopyButton text={v.link} label="Salin tautan" />
            <a href={v.link} target="_blank" rel="noreferrer" className={linkBtn}>
              Buka
            </a>
          </li>
        ))}
      </ul>
    </div>
  )
}
