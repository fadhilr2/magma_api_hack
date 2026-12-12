import type { Status } from '../api/types'
import { STATUS_LABEL } from '../lib/format'

const STATUS_COLOR: Record<Status, string> = {
  draft: 'bg-gray-100 text-gray-700',
  submitted: 'bg-amber-100 text-amber-800',
  returned: 'bg-orange-100 text-orange-800',
  approved: 'bg-green-100 text-green-800',
  sent: 'bg-sky-100 text-sky-800',
}

export function StatusBadge({ status }: { status: Status }) {
  return <span className={`rounded px-1.5 py-0.5 text-xs font-medium ${STATUS_COLOR[status]}`}>{STATUS_LABEL[status]}</span>
}
