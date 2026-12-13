import { type ReactNode, useState } from 'react'
import { Link, useParams, useSearchParams } from 'react-router'
import { messageFor } from '../api/client'
import { type DraftAction, useDraft, useDraftAction } from '../api/drafts'
import type { DraftDetail, Editable, RefSource, Role } from '../api/types'
import { useMe } from '../auth/session'
import { StatusBadge } from '../components/draft'
import Icon, { type IconName } from '../components/Icon'
import { STATUS_LABEL, formatTime } from '../lib/format'
import { Button, ErrorLine, SimBadge } from '../components/ui'
import OutputsTab from './draft/OutputsTab'
import ReceiptsTab from './draft/ReceiptsTab'
import VerificationTab from './draft/VerificationTab'

const EDITABLE_STATUSES = ['draft', 'returned']

const LOG_LABEL: Record<string, string> = {
  created: 'Draf dibuat',
  attached: 'Erupsi ditambahkan',
  new_data: 'Data baru tersedia',
  edit: 'Diubah',
  submit: 'Diajukan',
  approve: 'Disetujui',
  return: 'Dikembalikan',
  send: 'Dikirim',
  rebuild: 'Dibangun ulang',
}

export default function DraftView() {
  const id = Number(useParams().id)
  const draft = useDraft(id)
  const role = useMe().data!.role

  if (!Number.isInteger(id) || id <= 0) return <ErrorLine>Alamat draf tidak valid: nomor draf harus berupa angka, mis. /drafts/5.</ErrorLine>
  if (draft.isPending) return <p className="text-gray-500">Memuat…</p>
  if (draft.isError) return <ErrorLine>{messageFor(draft.error)}</ErrorLine>
  // key: a new version (own save, another user, rebuild) resets the form to the server's copy
  return <Workspace key={draft.data.version} d={draft.data} role={role} />
}

function Workspace({ d, role }: { d: DraftDetail; role: Role }) {
  const editing = role === 'operator' && EDITABLE_STATUSES.includes(d.status)
  const [form, setForm] = useState<Editable>(d.editable)
  const changes = changedFields(d.editable, form)
  const dirty = Object.keys(changes).length > 0

  return (
    <>
      <Link to="/" className="text-sm text-sky-700 hover:underline">
        ← Kembali
      </Link>
      <header className="mt-2 mb-4">
        <div className="flex flex-wrap items-center gap-2">
          {d.simulated && <SimBadge />}
          <StatusBadge status={d.status} />
          <span className="text-sm text-gray-500">
            #{d.id} · versi {d.version}
          </span>
        </div>
        <h1 className="mt-1 text-2xl font-semibold text-gray-900">{d.locked.title}</h1>
      </header>

      {d.new_data_note && (
        <p className="mb-4 rounded-md bg-amber-50 px-3 py-2 text-sm text-amber-900">
          {d.new_data_note} {role === 'operator' && 'Gunakan "Bangun ulang" untuk memuat data terbaru dari MAGMA.'}
        </p>
      )}

      <Actions d={d} role={role} dirty={dirty} />

      <div className="mt-6 grid gap-6 lg:grid-cols-[minmax(0,3fr)_minmax(0,2fr)]">
        <section className="min-w-0">
          <div className="mb-2 flex items-baseline justify-between gap-2">
            <h2 className="font-semibold text-gray-900">Pesan</h2>
            {d.body_frozen && <span className="text-xs text-gray-500">Dibekukan saat disetujui (versi {d.approved_version})</span>}
          </div>
          <pre className="rounded-lg border border-gray-200 bg-white p-4 font-sans text-sm leading-relaxed break-words whitespace-pre-wrap text-gray-900">
            {d.body}
          </pre>
          <Tabs d={d} />
          <div className="mt-4 space-y-2">
            {d.locked.notes.length > 0 && (
              <Fold title={`Catatan sistem (${d.locked.notes.length})`} open>
                <ul className="list-disc space-y-1 pl-5">
                  {d.locked.notes.map((n) => (
                    <li key={n}>{n}</li>
                  ))}
                </ul>
              </Fold>
            )}
            {d.locked.level_tasks && (
              <Fold title={`Tugas Pusdalops, status ${d.locked.level_tasks.term}`}>
                <ul className="list-disc space-y-1 pl-5">
                  {d.locked.level_tasks.items.map((t) => (
                    <li key={t}>{t}</li>
                  ))}
                </ul>
                <SourceLine source={d.locked.level_tasks.source} />
              </Fold>
            )}
            <Fold title={`Riwayat (${d.log.length})`}>
              <ol className="space-y-2">
                {d.log.map((l, i) => (
                  <li key={i}>
                    <span className="font-medium">{LOG_LABEL[l.action] ?? l.action}</span>{' '}
                    <span className="text-gray-500">
                      oleh {l.user ?? 'sistem'} · {formatTime(l.at)} · versi {l.version}
                      {l.to_status && l.from_status !== l.to_status && ` · ${STATUS_LABEL[l.to_status]}`}
                    </span>
                    {l.note && <div className="text-gray-700">“{l.note}”</div>}
                  </li>
                ))}
              </ol>
            </Fold>
          </div>
        </section>

        <section className="min-w-0">
          <h2 className="mb-2 font-semibold text-gray-900">Isian operator</h2>
          {d.status === 'returned' && <ReturnNote d={d} />}
          {d.status === 'sent' && d.receipts_summary && (
            <p className="mb-3 rounded-md bg-sky-50 px-3 py-2 text-sm text-sky-900">
              Terkirim {formatTime(d.sent_at)} oleh {d.sent_by}. {d.receipts_summary.total} desa menerima tautan,{' '}
              {d.receipts_summary.confirmed} sudah mengonfirmasi. (Rincian penerimaan: FE3.)
            </p>
          )}
          <OperatorForm d={d} editing={editing} form={form} setForm={setForm} changes={changes} />
        </section>
      </div>
    </>
  )
}

type TabKey = 'verifikasi' | 'keluaran' | 'penerimaan'

/** Panels right under the message (message → verification → outputs), shown as cards so they
 *  read as clickable; the open one is in the URL (?tab=…). Clicking the open card closes it.
 *  Nothing loads until a panel is opened. */
function Tabs({ d }: { d: DraftDetail }) {
  const [params, setParams] = useSearchParams()
  const sent = d.status === 'sent'
  const tabs: { key: TabKey; label: string; hint: string; icon: IconName }[] = [
    { key: 'verifikasi', label: 'Verifikasi', hint: 'Kamera, seismograf, siaran pers', icon: 'eye' },
    { key: 'keluaran', label: 'Keluaran', hint: 'WhatsApp, media sosial, pengeras suara, cetak', icon: 'megaphone' },
    ...(sent ? [{ key: 'penerimaan' as const, label: 'Penerimaan', hint: 'Desa yang sudah konfirmasi', icon: 'receipt' as const }] : []),
  ]
  const asked = params.get('tab') as TabKey | null
  const open = tabs.some((t) => t.key === asked) ? asked : sent && !params.has('tab') ? 'penerimaan' : null
  const select = (k: TabKey | null) =>
    setParams((p) => {
      p.set('tab', k ?? 'none')
      return p
    }, { replace: true })

  return (
    <section className="mt-4">
      <div role="tablist" className="grid gap-2 sm:grid-cols-2 xl:grid-cols-3">
        {tabs.map((t) => {
          const active = open === t.key
          return (
            <button
              key={t.key}
              type="button"
              role="tab"
              aria-selected={active}
              aria-expanded={active}
              onClick={() => select(active ? null : t.key)}
              className={`flex cursor-pointer items-center justify-between gap-3 rounded-lg border px-4 py-3 text-left shadow-sm transition-colors ${active ? 'border-sky-600 bg-sky-50 ring-1 ring-sky-600' : 'border-gray-300 bg-white hover:border-sky-500 hover:bg-sky-50'}`}
            >
              <Icon name={t.icon} className={`h-6 w-6 ${active ? 'text-sky-700' : 'text-gray-500'}`} />
              <span className="mr-auto min-w-0">
                <span className={`block font-semibold ${active ? 'text-sky-900' : 'text-gray-900'}`}>{t.label}</span>
                <span className="block text-xs text-gray-600">{t.hint}</span>
              </span>
              <span aria-hidden className={`shrink-0 text-lg ${active ? 'text-sky-700' : 'text-gray-400'}`}>
                {active ? '▴' : '▾'}
              </span>
            </button>
          )
        })}
      </div>
      {open && (
        <div role="tabpanel" className="mt-3 rounded-lg border border-gray-200 bg-white p-4">
          {open === 'verifikasi' && <VerificationTab id={d.id} />}
          {open === 'keluaran' && <OutputsTab id={d.id} />}
          {open === 'penerimaan' && <ReceiptsTab id={d.id} villages={d.locked.villages} log={d.log} />}
        </div>
      )}
    </section>
  )
}

function Fold({ title, open, children }: { title: string; open?: boolean; children: ReactNode }) {
  return (
    <details open={open} className="rounded-lg border border-gray-200 bg-white px-4 py-2 text-sm">
      <summary className="cursor-pointer py-1 font-medium text-gray-800">{title}</summary>
      <div className="pt-2 pb-1">{children}</div>
    </details>
  )
}

function SourceLine({ source }: { source: RefSource | string | null | undefined }) {
  if (!source) return null
  if (typeof source === 'string') return <p className="mt-2 text-xs text-gray-500">Sumber: {source}</p>
  return (
    <p className="mt-2 text-xs text-gray-500">
      Sumber: {source.citation}
      {source.table && `, ${source.table}`}
      {source.url && (
        <>
          {' · '}
          <a href={source.url} target="_blank" rel="noreferrer" className="text-sky-700 underline">
            dokumen
          </a>
        </>
      )}
      {source.checked === false && ' · belum dicocokkan dengan PDF'}
    </p>
  )
}

function ReturnNote({ d }: { d: DraftDetail }) {
  const last = [...d.log].reverse().find((l) => l.action === 'return')
  if (!last?.note) return null
  return (
    <div className="mb-3 rounded-md bg-amber-50 px-3 py-2 text-sm text-amber-900">
      <div className="font-medium">Dikembalikan oleh {last.user}:</div>
      <div>“{last.note}”</div>
    </div>
  )
}

// --- actions --------------------------------------------------------------------

type Pending = 'send' | 'rebuild' | 'return' | null

function Actions({ d, role, dirty }: { d: DraftDetail; role: Role; dirty: boolean }) {
  const action = useDraftAction(d.id)
  const [pending, setPending] = useState<Pending>(null)
  const [note, setNote] = useState('')
  const run = (a: DraftAction) => action.mutate(a, { onSuccess: () => (setPending(null), setNote('')) })
  const selected = d.editable.selected_village_ids.length

  const buttons: ReactNode[] = []
  if (role === 'operator') {
    if (EDITABLE_STATUSES.includes(d.status))
      buttons.push(
        <Button
          key="submit"
          variant="primary"
          icon="submit"
          onClick={() => run({ type: 'submit' })}
          disabled={action.isPending || dirty}
          title={dirty ? 'Simpan perubahan dulu' : undefined}
        >
          Ajukan untuk persetujuan
        </Button>,
      )
    if (d.status === 'approved')
      buttons.push(
        <Button key="send" variant="primary" icon="send" onClick={() => setPending('send')} disabled={action.isPending}>
          Kirim
        </Button>,
      )
    if (d.status !== 'sent')
      buttons.push(
        <Button key="rebuild" icon="refresh" onClick={() => setPending('rebuild')} disabled={action.isPending}>
          Bangun ulang
        </Button>,
      )
  } else if (d.status === 'submitted') {
    buttons.push(
      <Button key="approve" variant="primary" icon="check" onClick={() => run({ type: 'approve', version: d.version })} disabled={action.isPending}>
        Setujui versi {d.version}
      </Button>,
      <Button key="return" icon="undo" onClick={() => setPending('return')} disabled={action.isPending}>
        Kembalikan
      </Button>,
    )
  }

  const hint =
    role === 'operator'
      ? d.status === 'submitted'
        ? 'Menunggu persetujuan koordinator.'
        : d.status === 'sent'
          ? 'Pesan sudah dikirim.'
          : null
      : d.status === 'submitted'
        ? 'Periksa pesan, lalu setujui versi ini atau kembalikan dengan catatan.'
        : 'Tidak ada tindakan untuk koordinator pada status ini.'

  return (
    <div className="rounded-lg border border-gray-200 bg-white p-4">
      <div className="flex flex-wrap items-center gap-2">
        {buttons}
        {hint && <span className="text-sm text-gray-500">{hint}</span>}
      </div>

      {pending === 'send' && (
        <Confirm
          text={`Kirim pesan ini? Tautan dibuat untuk ${selected} desa yang dipilih. Setelah ini pesan tidak bisa diubah.`}
          yes="Ya, kirim"
          busy={action.isPending}
          onYes={() => run({ type: 'send' })}
          onNo={() => setPending(null)}
        />
      )}
      {pending === 'rebuild' && (
        <Confirm
          text="Ambil ulang data dari MAGMA? Isian operator tetap ada, status kembali ke Draf dan perlu diajukan lagi."
          yes="Ya, bangun ulang"
          busy={action.isPending}
          onYes={() => run({ type: 'rebuild' })}
          onNo={() => setPending(null)}
        />
      )}
      {pending === 'return' && (
        <div className="mt-3 space-y-2 border-t border-gray-100 pt-3">
          <label className="block text-sm">
            <span className="text-gray-700">Apa yang perlu diubah operator?</span>
            <textarea
              value={note}
              onChange={(e) => setNote(e.target.value)}
              maxLength={1000}
              rows={3}
              className="mt-1 block w-full rounded-md border border-gray-300 px-3 py-2"
            />
          </label>
          <div className="flex gap-2">
            <Button variant="danger" icon="undo" disabled={!note.trim() || action.isPending} onClick={() => run({ type: 'return', note: note.trim() })}>
              Kembalikan ke operator
            </Button>
            <Button icon="close" onClick={() => setPending(null)}>Batal</Button>
          </div>
        </div>
      )}
      {action.isError && (
        <div className="mt-3">
          <ErrorLine>{messageFor(action.error)}</ErrorLine>
        </div>
      )}
    </div>
  )
}

function Confirm(props: { text: string; yes: string; busy: boolean; onYes: () => void; onNo: () => void }) {
  return (
    <div className="mt-3 space-y-2 border-t border-gray-100 pt-3 text-sm">
      <p className="text-gray-800">{props.text}</p>
      <div className="flex gap-2">
        <Button variant="primary" icon="check" onClick={props.onYes} disabled={props.busy}>
          {props.busy ? 'Memproses…' : props.yes}
        </Button>
        <Button icon="close" onClick={props.onNo} disabled={props.busy}>
          Batal
        </Button>
      </div>
    </div>
  )
}

// --- operator form --------------------------------------------------------------

const input = 'mt-1 block w-full rounded-md border border-gray-300 px-3 py-2 text-sm disabled:bg-gray-50 disabled:text-gray-700'

/** Compared by content: the order of selected villages and of note keys doesn't matter. */
function canonical(k: keyof Editable, v: Editable[keyof Editable]): string {
  if (k === 'selected_village_ids') return JSON.stringify([...(v as number[])].sort((a, b) => a - b))
  if (k === 'village_notes') return JSON.stringify(Object.entries(v as Record<string, string>).sort(([a], [b]) => a.localeCompare(b)))
  return JSON.stringify(v)
}

function changedFields(from: Editable, to: Editable): Partial<Editable> {
  const out: Partial<Editable> = {}
  for (const k of Object.keys(to) as (keyof Editable)[]) {
    if (canonical(k, from[k]) !== canonical(k, to[k])) (out as Record<string, unknown>)[k] = to[k]
  }
  return out
}

function OperatorForm({
  d,
  editing,
  form,
  setForm,
  changes,
}: {
  d: DraftDetail
  editing: boolean
  form: Editable
  setForm: (f: Editable | ((f: Editable) => Editable)) => void
  changes: Partial<Editable>
}) {
  const action = useDraftAction(d.id)
  const dirty = Object.keys(changes).length > 0
  const set = <K extends keyof Editable>(k: K, v: Editable[K]) => setForm((f) => ({ ...f, [k]: v }))

  const toggle = (vid: number, on: boolean) =>
    set('selected_village_ids', on ? [...form.selected_village_ids, vid].sort((a, b) => a - b) : form.selected_village_ids.filter((x) => x !== vid))
  const setVillageNote = (vid: number, text: string) => {
    const notes = { ...form.village_notes }
    if (text) notes[String(vid)] = text
    else delete notes[String(vid)]
    set('village_notes', notes)
  }

  return (
    <form
      className="space-y-4 rounded-lg border border-gray-200 bg-white p-4"
      onSubmit={(e) => {
        e.preventDefault()
        action.mutate({ type: 'edit', version: d.version, editable: changes })
      }}
    >
      {!editing && <p className="text-xs text-gray-500">Hanya operator yang bisa mengubah, dan hanya pada status Draf atau Dikembalikan.</p>}
      <label className="block text-sm">
        <span className="text-gray-700">Kontak Pusdalops</span>
        <input value={form.pusdalops_contact} onChange={(e) => set('pusdalops_contact', e.target.value)} disabled={!editing} maxLength={200} className={input} />
      </label>
      <label className="block text-sm">
        <span className="text-gray-700">Catatan untuk semua penerima</span>
        <textarea value={form.notes} onChange={(e) => set('notes', e.target.value)} disabled={!editing} maxLength={2000} rows={3} className={input} />
      </label>

      <fieldset className="text-sm">
        <legend className="text-gray-700">
          Desa penerima ({form.selected_village_ids.length} dari {d.locked.villages.length})
        </legend>
        {d.locked.villages.length === 0 && (
          <p className="mt-1 text-gray-500">
            Belum ada desa saat draf dibuat. Tambahkan di <Link to="/villages" className="text-sky-700 underline">Desa</Link>, lalu bangun ulang.
          </p>
        )}
        <ul className="mt-2 space-y-3">
          {d.locked.villages.map((v) => {
            const on = form.selected_village_ids.includes(v.id)
            return (
              <li key={v.id} className="rounded-md border border-gray-200 p-3">
                <label className="flex items-start gap-2">
                  <input type="checkbox" className="mt-1" checked={on} onChange={(e) => toggle(v.id, e.target.checked)} disabled={!editing} />
                  <span>
                    <span className="font-medium text-gray-900">{v.name}</span>
                    {v.kecamatan && <span className="text-gray-500">, Kec. {v.kecamatan}</span>}
                    <span className="block text-xs text-gray-500">
                      {v.zone_line ?? (!v.zones_available ? 'Zona belum tersedia' : v.krb_label ?? 'Di luar KRB gunung ini')}
                      {v.contact_label && ` · ${v.contact_label}`}
                    </span>
                  </span>
                </label>
                {on && (editing || form.village_notes[String(v.id)]) && (
                  <input
                    placeholder="Catatan khusus desa ini (opsional)"
                    value={form.village_notes[String(v.id)] ?? ''}
                    onChange={(e) => setVillageNote(v.id, e.target.value)}
                    disabled={!editing}
                    maxLength={1000}
                    className={input}
                  />
                )}
              </li>
            )
          })}
        </ul>
      </fieldset>

      {editing && (
        <div className="flex flex-wrap items-center gap-2">
          <Button type="submit" variant="primary" icon="save" disabled={!dirty || action.isPending}>
            {action.isPending ? 'Menyimpan…' : 'Simpan'}
          </Button>
          {dirty && (
            <>
              <Button icon="undo" onClick={() => setForm(d.editable)} disabled={action.isPending}>
                Batalkan perubahan
              </Button>
              <span className="text-sm text-amber-700">Belum disimpan; simpan sebelum mengajukan.</span>
            </>
          )}
        </div>
      )}
      {action.isError && <ErrorLine>{messageFor(action.error)}</ErrorLine>}
    </form>
  )
}
