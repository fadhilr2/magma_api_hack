import type { ReactNode } from 'react'
import { messageFor } from '../../api/client'
import { useOutputs } from '../../api/drafts'
import CopyButton from '../../components/CopyButton'
import { ErrorLine } from '../../components/ui'

const pre = 'max-h-80 overflow-auto rounded-md bg-gray-50 p-3 font-sans text-sm break-words whitespace-pre-wrap text-gray-900'
const linkBtn =
  'inline-flex min-h-10 items-center rounded-md border border-gray-300 bg-white px-4 text-sm font-medium text-gray-800 hover:bg-gray-50'

export default function OutputsTab({ id }: { id: number }) {
  const q = useOutputs(id, true)
  if (q.isPending) return <p className="text-gray-500">Memuat…</p>
  if (q.isError) return <ErrorLine>{messageFor(q.error)}</ErrorLine>
  const o = q.data
  const sent = o.status === 'sent'

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center gap-3">
        <p className="text-sm text-gray-600">
          {o.frozen ? 'Dibekukan saat disetujui: inilah teks yang dikirim.' : 'Pratinjau: berubah jika draf diubah.'}{' '}
          {!sent && 'Tautan tiap desa dibuat saat pesan dikirim.'}
        </p>
        <a href={`/api/drafts/${id}/print`} target="_blank" rel="noreferrer" className={`${linkBtn} ml-auto`}>
          Cetak A4
        </a>
      </div>

      <Group title={`WhatsApp per desa (${o.whatsapp.length})`} empty={o.whatsapp.length === 0}>
        {o.whatsapp.map((w) => (
          <Card key={w.village_id} title={w.name} text={w.text}>
            <a href={w.wa_url} target="_blank" rel="noreferrer" className={linkBtn}>
              Buka WhatsApp
            </a>
          </Card>
        ))}
      </Group>

      <Group title="Media sosial">
        <Card title="Takarir (caption)" text={o.social} />
      </Group>

      <Group title={`Pengeras suara (${o.loudspeaker.length})`} empty={o.loudspeaker.length === 0}>
        {o.loudspeaker.map((l) => (
          <Card key={l.village_id} title={l.name} text={l.text} />
        ))}
      </Group>
    </div>
  )
}

function Group({ title, empty, children }: { title: string; empty?: boolean; children: ReactNode }) {
  return (
    <section>
      <h3 className="mb-2 font-semibold text-gray-900">{title}</h3>
      {empty ? <p className="text-sm text-gray-500">Tidak ada desa yang dipilih.</p> : <div className="grid gap-3 lg:grid-cols-2">{children}</div>}
    </section>
  )
}

function Card({ title, text, children }: { title: string; text: string; children?: ReactNode }) {
  return (
    <div className="min-w-0 rounded-lg border border-gray-200 bg-white p-3">
      <div className="mb-2 flex flex-wrap items-center gap-2">
        <span className="font-medium text-gray-900">{title}</span>
        <span className="ml-auto flex gap-2">
          <CopyButton text={text} />
          {children}
        </span>
      </div>
      <pre className={pre}>{text}</pre>
    </div>
  )
}
