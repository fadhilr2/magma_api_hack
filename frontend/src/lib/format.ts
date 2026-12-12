import type { Status } from '../api/types'

export const STATUS_LABEL: Record<Status, string> = {
  draft: 'Draf',
  submitted: 'Menunggu persetujuan',
  returned: 'Dikembalikan',
  approved: 'Disetujui',
  sent: 'Terkirim',
}

const TIME = new Intl.DateTimeFormat('id-ID', {
  day: '2-digit',
  month: 'short',
  hour: '2-digit',
  minute: '2-digit',
  timeZone: 'Asia/Jakarta',
  timeZoneName: 'short',
})

export function formatTime(iso: string | null | undefined): string {
  return iso ? TIME.format(new Date(iso)) : '-'
}

/** MAGMA volcano level number → its official term. */
export const LEVEL_TERM: Record<number, string> = { 1: 'Level I (Normal)', 2: 'Level II (Waspada)', 3: 'Level III (Siaga)', 4: 'Level IV (Awas)' }
