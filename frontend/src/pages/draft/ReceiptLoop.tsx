import type { LogEntry, Receipts } from '../../api/types'
import { formatTime } from '../../lib/format'

/**
 * The closed loop of one sent warning, from detection to the last village's "Diterima".
 *
 * Starts at "Draf dibuat" (the watcher's detection), not at MAGMA's event time: a simulation
 * replays an old event, and the app only measures its own part of the chain. Uses sent and
 * confirmed times only; "opened" is left out because link previews can record it before anyone
 * reads the message.
 */

const MIN = 60_000

/** "40 dtk", "6 mnt", "2 j 5 mnt" */
function formatDuration(ms: number): string {
  const s = Math.max(0, Math.round(ms / 1000))
  if (s < 60) return `${s} dtk`
  const m = Math.round(s / 60)
  if (m < 60) return `${m} mnt`
  const h = Math.floor(m / 60)
  return m % 60 ? `${h} j ${m % 60} mnt` : `${h} j`
}

type Step = { label: string; at: string | null; pending?: string }

/** Last occurrence of an action: after a return, the second submit is the one that counts. */
function lastAt(log: LogEntry[], action: string): string | null {
  const hits = log.filter((l) => l.action === action).map((l) => l.at).sort()
  return hits.length ? hits[hits.length - 1] : null
}

function loopSteps(log: LogEntry[], r: Receipts): Step[] {
  const created = log.filter((l) => l.action === 'created').map((l) => l.at).sort()[0] ?? null
  const confirmed = r.villages.map((v) => v.confirmed_at).filter((t): t is string => !!t).sort()
  const left = r.total - r.confirmed
  return [
    { label: 'Draf dibuat', at: created },
    { label: 'Diajukan', at: lastAt(log, 'submit') },
    { label: 'Disetujui', at: lastAt(log, 'approve') },
    { label: 'Dikirim', at: r.sent_at ?? lastAt(log, 'send') },
    { label: 'Desa pertama', at: confirmed[0] ?? null, pending: 'belum ada' },
    {
      label: 'Desa terakhir',
      at: left === 0 && confirmed.length ? confirmed[confirmed.length - 1] : null,
      pending: `${left} desa belum`,
    },
  ]
}

const gap = (a: string | null, b: string | null) => (a && b ? new Date(b).getTime() - new Date(a).getTime() : null)

/** ``now``: when the receipts were last fetched (they refresh every 15 s), so render stays pure. */
export default function ReceiptLoop({ log, r, now }: { log: LogEntry[]; r: Receipts; now: number }) {
  const steps = loopSteps(log, r)
  const created = steps[0].at
  const sent = steps[3].at
  const allIn = steps[5].at
  const toSend = gap(created, sent)
  const toAll = gap(sent, allIn)
  const sinceSent = sent ? now - new Date(sent).getTime() : null

  return (
    <div className="space-y-4 rounded-lg border border-gray-200 bg-white p-4">
      <div className="grid gap-3 sm:grid-cols-2">
        <Stat label="Deteksi → kirim" value={toSend != null ? formatDuration(toSend) : '-'} sub="Dari draf dibuat sampai pesan dikirim" />
        {toAll != null ? (
          <Stat label="Kirim → semua desa konfirmasi" value={formatDuration(toAll)} sub={`${r.total} desa`} />
        ) : (
          <Stat
            label="Kirim → semua desa konfirmasi"
            value={`${r.total - r.confirmed} desa belum`}
            sub={sinceSent != null ? `${formatDuration(sinceSent)} sejak dikirim` : ''}
            warn
          />
        )}
      </div>

      <ol className="flex flex-wrap items-stretch gap-y-3 text-sm" aria-label="Alur pesan">
        {steps.map((s, i) => {
          const d = i > 0 ? gap(steps[i - 1].at, s.at) : null
          return (
            <li key={s.label} className="flex items-center">
              {i > 0 && (
                <span className="flex flex-col items-center px-2 text-xs text-gray-500" aria-hidden>
                  <span>{d != null ? formatDuration(d) : ' '}</span>
                  <span className={`h-0.5 w-8 rounded ${s.at ? 'bg-gray-400' : 'border-t-2 border-dashed border-gray-300 bg-transparent'}`} />
                </span>
              )}
              <span
                className={`rounded-md border px-2.5 py-1.5 ${s.at ? 'border-gray-300 bg-gray-50' : 'border-dashed border-amber-400 bg-amber-50'}`}
                title={s.at ? formatTime(s.at) : undefined}
              >
                <span className="block font-medium text-gray-900">
                  {s.at ? '✔ ' : '… '}
                  {s.label}
                </span>
                <span className="block text-xs text-gray-600">{s.at ? formatTime(s.at) : s.pending}</span>
                {i > 0 && d != null && <span className="sr-only">, {formatDuration(d)} setelah langkah sebelumnya</span>}
              </span>
            </li>
          )
        })}
      </ol>

      {sent && <VillageLanes r={r} sent={sent} now={now} />}
    </div>
  )
}

function Stat({ label, value, sub, warn }: { label: string; value: string; sub: string; warn?: boolean }) {
  return (
    <div className={`rounded-md border px-3 py-2 ${warn ? 'border-amber-300 bg-amber-50' : 'border-gray-200 bg-gray-50'}`}>
      <div className="text-xs text-gray-600">{label}</div>
      <div className="text-2xl font-semibold text-gray-900">{value}</div>
      {sub && <div className="text-xs text-gray-600">{sub}</div>}
    </div>
  )
}

/** One lane per village on a shared minute axis: green to its confirmation, amber up to now. */
function VillageLanes({ r, sent, now }: { r: Receipts; sent: string; now: number }) {
  const t0 = new Date(sent).getTime()
  const end = (v: Receipts['villages'][number]) => (v.confirmed_at ? new Date(v.confirmed_at).getTime() : now) - t0
  const span = Math.max(MIN, ...r.villages.map(end))
  const ticks = [0, span / 2, span]

  return (
    <div>
      <h3 className="mb-2 text-sm font-semibold text-gray-900">Waktu sampai konfirmasi, per desa</h3>
      <div className="mb-2 flex gap-4 text-xs text-gray-600">
        <span className="flex items-center gap-1">
          <span className="inline-block h-2 w-4 rounded-sm bg-green-600" /> ✔ Dikonfirmasi
        </span>
        <span className="flex items-center gap-1">
          <span className="inline-block h-2 w-4 rounded-sm bg-amber-400" /> … Belum, sampai sekarang
        </span>
      </div>
      <ul className="space-y-1.5">
        {r.villages.map((v) => {
          const ms = end(v)
          const ok = !!v.confirmed_at
          const pct = Math.max(1, (ms / span) * 100)
          const text = ok ? `✔ ${formatDuration(ms)}` : `… ${formatDuration(ms)}`
          const tip = ok
            ? `${v.name}: dikonfirmasi ${formatTime(v.confirmed_at)}, ${formatDuration(ms)} setelah dikirim`
            : `${v.name}: belum konfirmasi, ${formatDuration(ms)} sejak dikirim`
          return (
            <li key={v.village_id} className="grid grid-cols-[minmax(0,8rem)_1fr_4.5rem] items-center gap-2 text-sm" title={tip}>
              <span className="truncate text-gray-900">{v.name}</span>
              <span className="relative h-3 rounded-sm bg-gray-100" role="img" aria-label={tip}>
                <span
                  className={`absolute inset-y-0 left-0 rounded-r ${ok ? 'bg-green-600' : 'bg-amber-400'}`}
                  style={{ width: `${pct}%` }}
                />
              </span>
              <span className="text-right text-xs whitespace-nowrap text-gray-700">{text}</span>
            </li>
          )
        })}
      </ul>
      <div className="mt-1 grid grid-cols-[minmax(0,8rem)_1fr_4.5rem] gap-2 text-xs text-gray-500" aria-hidden>
        <span />
        <span className="flex justify-between">
          {ticks.map((t, i) => (
            <span key={i}>{i === 0 ? 'Dikirim' : `+${formatDuration(t)}`}</span>
          ))}
        </span>
        <span />
      </div>
    </div>
  )
}
