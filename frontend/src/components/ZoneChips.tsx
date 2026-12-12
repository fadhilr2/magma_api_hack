import type { Zones } from '../api/types'

const KRB_COLOR: Record<number, string> = {
  3: 'bg-red-100 text-red-800',
  2: 'bg-orange-100 text-orange-800',
  1: 'bg-yellow-100 text-yellow-800',
}
const KRB_LABEL: Record<number, string> = { 1: 'KRB I', 2: 'KRB II', 3: 'KRB III' }

function Chip({ className = 'bg-gray-100 text-gray-700', title, children }: { className?: string; title?: string; children: string }) {
  return (
    <span title={title} className={`rounded px-1.5 py-0.5 text-xs ${className}`}>
      {children}
    </span>
  )
}

/** The hazard zones MAGMA gives for a point (my-location), as short labels. */
export default function ZoneChips({ zones }: { zones: Zones }) {
  const chips = []
  if (zones.krb)
    chips.push(
      <Chip key="krb" className={KRB_COLOR[zones.krb.level]} title={zones.krb.remark ?? undefined}>
        {`${KRB_LABEL[zones.krb.level] ?? `KRB ${zones.krb.level}`}${zones.krb.volcano_name ? ` · ${zones.krb.volcano_name}` : ''}`}
      </Chip>,
    )
  else chips.push(<Chip key="krb">Di luar KRB</Chip>)
  if (zones.volcano_advisory)
    chips.push(
      <Chip key="adv" title={zones.volcano_advisory.remark ?? undefined}>
        {`Kawasan imbauan${zones.volcano_advisory.name ? ` · ${zones.volcano_advisory.name}` : ''}`}
      </Chip>,
    )
  if (zones.ground_movement?.level)
    chips.push(
      <Chip key="gm" title={zones.ground_movement.keterangan ?? undefined}>
        {`Gerakan tanah: ${zones.ground_movement.level}`}
      </Chip>,
    )
  if (zones.earthquake?.kelas)
    chips.push(
      <Chip key="eq" title={zones.earthquake.keterangan ?? undefined}>
        {`Gempa: ${zones.earthquake.kelas}`}
      </Chip>,
    )
  if (zones.tsunami?.level)
    chips.push(
      <Chip key="ts" title={zones.tsunami.wilayah ?? undefined}>
        {`Tsunami: ${zones.tsunami.level}`}
      </Chip>,
    )
  return <span className="flex flex-wrap gap-1">{chips}</span>
}
