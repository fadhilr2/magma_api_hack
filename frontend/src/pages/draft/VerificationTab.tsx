import { useState, type ReactNode } from 'react'
import { messageFor } from '../../api/client'
import { useVerification } from '../../api/drafts'
import type { Section } from '../../api/types'
import { Button, ErrorLine } from '../../components/ui'
import { formatTime } from '../../lib/format'

export default function VerificationTab({ id }: { id: number }) {
  const q = useVerification(id, true)
  if (q.isPending) return <p className="text-gray-500">Mengambil data dari MAGMA…</p>
  if (q.isError) return <ErrorLine>{messageFor(q.error)}</ErrorLine>
  const v = q.data

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center gap-3 text-sm">
        <p className="text-gray-600">
          {v.hazard === 'volcano'
            ? `Periksa kejadian ${v.subject_name ? `G. ${v.subject_name}` : ''} sebelum mengajukan. Gambar dimuat langsung dari server MAGMA.`
            : 'Periksa laporan PVMBG di MAGMA sebelum mengajukan. Kamera, seismograf dan siaran pers hanya tersedia untuk gunung api.'}
        </p>
        <Button icon="refresh" onClick={() => q.refetch()} disabled={q.isFetching} className="ml-auto">
          {q.isFetching ? 'Memuat…' : 'Muat ulang'}
        </Button>
      </div>

      {v.reports.length > 0 && (
        <Block title="Laporan MAGMA">
          <ul className="space-y-1 text-sm">
            {v.reports.map((r) => (
              <li key={r.url}>
                <a href={r.url} target="_blank" rel="noreferrer" className="text-sky-700 underline">
                  {r.label ?? r.url}
                </a>
              </li>
            ))}
          </ul>
        </Block>
      )}

      {v.hazard === 'volcano' && (
      <>
      <SectionBlock title="Kamera (CCTV)" section={v.cameras} empty="Tidak ada kamera untuk gunung ini.">
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {v.cameras.items.map((c, i) => (
            <Frame
              key={c.id ?? i}
              src={c.image_url}
              alt={`Kamera ${c.station ?? ''}`}
              caption={[c.station, c.sensor].filter(Boolean).join(' · ')}
              sub={c.captured_at ? formatTime(c.captured_at) : 'waktu tidak diketahui'}
              old={c.stale}
            />
          ))}
        </div>
      </SectionBlock>

      <SectionBlock title="Seismograf" section={v.seismographs} empty="Tidak ada seismogram untuk gunung ini.">
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {v.seismographs.items.map((s, i) => (
            <Frame key={s.scnl ?? i} src={s.image_url} alt={`Seismogram ${s.station ?? ''}`} caption={[s.station, s.channel].filter(Boolean).join(' · ')} />
          ))}
        </div>
      </SectionBlock>

      <SectionBlock title="Siaran pers PVMBG" section={v.press_releases} empty="Belum ada siaran pers untuk gunung ini.">
        <ul className="divide-y divide-gray-100 text-sm">
          {v.press_releases.items.map((p, i) => (
            <li key={p.url ?? i} className="py-2">
              {p.url ? (
                <a href={p.url} target="_blank" rel="noreferrer" className="text-sky-700 underline">
                  {p.title}
                </a>
              ) : (
                p.title
              )}
              <div className="text-xs text-gray-500">{[p.date, p.letter_number].filter(Boolean).join(' · ')}</div>
            </li>
          ))}
        </ul>
      </SectionBlock>
      </>
      )}
    </div>
  )
}

function Block({ title, aside, children }: { title: string; aside?: ReactNode; children: ReactNode }) {
  return (
    <section>
      <div className="mb-2 flex flex-wrap items-baseline gap-2">
        <h3 className="font-semibold text-gray-900">{title}</h3>
        {aside}
      </div>
      {children}
    </section>
  )
}

function SectionBlock<T>({ title, section, empty, children }: { title: string; section: Section<T>; empty: string; children: ReactNode }) {
  const aside = section.stale ? (
    <span className="text-xs text-amber-700">data cache, diambil {formatTime(section.fetched_at)}</span>
  ) : null
  return (
    <Block title={title} aside={aside}>
      {section.error ? (
        <ErrorLine>Tidak dapat dimuat dari MAGMA: {section.error}</ErrorLine>
      ) : section.items.length === 0 ? (
        <p className="text-sm text-gray-500">{empty}</p>
      ) : (
        children
      )}
    </Block>
  )
}

function Frame({ src, alt, caption, sub, old }: { src: string | null; alt: string; caption: string; sub?: string; old?: boolean }) {
  const [broken, setBroken] = useState(false)
  return (
    <figure className="overflow-hidden rounded-lg border border-gray-200 bg-white">
      {src && !broken ? (
        <a href={src} target="_blank" rel="noreferrer">
          <img src={src} alt={alt} loading="lazy" onError={() => setBroken(true)} className="aspect-video w-full bg-gray-100 object-cover" />
        </a>
      ) : (
        <div className="flex aspect-video items-center justify-center bg-gray-100 text-sm text-gray-500">Gambar tidak tersedia</div>
      )}
      <figcaption className="px-3 py-2 text-sm">
        <div className="text-gray-900">{caption || '-'}</div>
        {(sub || old) && (
          <div className="text-xs text-gray-500">
            {sub}
            {old && <span className="ml-2 rounded bg-amber-100 px-1 text-amber-800">lama</span>}
          </div>
        )}
      </figcaption>
    </figure>
  )
}
