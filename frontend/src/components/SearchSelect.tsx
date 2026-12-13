import { type KeyboardEvent, useEffect, useId, useRef, useState } from 'react'

/** A plain string is its own value and label; {value, label} shows a name but stores an id. */
export type SearchOption = string | { value: string; label: string }

type Row = { value: string; label: string; custom?: boolean }

/**
 * A dropdown with a search bar: click to open, type to filter, pick with the mouse
 * or arrow keys + Enter. With allowCustom, text that matches no option can still be
 * used ("Pakai …"), so a name missing from the list never blocks the form.
 */
export default function SearchSelect({
  label,
  value,
  options,
  onChange,
  placeholder = 'Pilih…',
  loading = false,
  required = false,
  disabled = false,
  allowCustom = true,
  emptyText = 'Tidak ada pilihan.',
}: {
  label: string
  value: string
  options: SearchOption[]
  onChange: (value: string) => void
  placeholder?: string
  loading?: boolean
  required?: boolean
  disabled?: boolean
  allowCustom?: boolean
  emptyText?: string
}) {
  const [open, setOpen] = useState(false)
  const [query, setQuery] = useState('')
  const [active, setActive] = useState(0)
  const root = useRef<HTMLDivElement>(null)
  const search = useRef<HTMLInputElement>(null)
  const listId = useId()

  const opts: Row[] = options.map((o) => (typeof o === 'string' ? { value: o, label: o } : o))
  const selected = opts.find((o) => o.value === value)
  const q = query.trim().toLowerCase()
  const shown = q ? opts.filter((o) => o.label.toLowerCase().includes(q)) : opts
  const exact = opts.some((o) => o.label.toLowerCase() === q)
  const custom = allowCustom && q && !exact ? query.trim() : null
  const rows: Row[] = custom ? [...shown, { value: custom, label: custom, custom: true }] : shown

  // Close on a click outside.
  useEffect(() => {
    if (!open) return
    const onDown = (e: MouseEvent) => {
      if (root.current && !root.current.contains(e.target as Node)) setOpen(false)
    }
    document.addEventListener('mousedown', onDown)
    return () => document.removeEventListener('mousedown', onDown)
  }, [open])

  function openList() {
    if (disabled) return
    setQuery('')
    setActive(Math.max(0, opts.findIndex((o) => o.value === value)))
    setOpen(true)
    setTimeout(() => search.current?.focus(), 0)
  }

  function pick(v: string) {
    onChange(v)
    setOpen(false)
  }

  function onKey(e: KeyboardEvent<HTMLInputElement>) {
    if (e.key === 'ArrowDown') {
      e.preventDefault()
      setActive((i) => Math.min(rows.length - 1, i + 1))
    } else if (e.key === 'ArrowUp') {
      e.preventDefault()
      setActive((i) => Math.max(0, i - 1))
    } else if (e.key === 'Enter') {
      e.preventDefault() // never submit the form from the search bar
      if (rows[active] !== undefined) pick(rows[active].value)
    } else if (e.key === 'Escape') {
      e.preventDefault()
      setOpen(false)
    }
  }

  const shownLabel = selected?.label ?? value

  return (
    <div ref={root} className="relative">
      <span className="text-gray-700">{label}</span>
      <button
        type="button"
        aria-haspopup="listbox"
        aria-expanded={open}
        disabled={disabled}
        onClick={() => (open ? setOpen(false) : openList())}
        className="mt-1 flex w-full items-center justify-between rounded-md border border-gray-300 bg-white px-3 py-2 text-left text-sm disabled:cursor-not-allowed disabled:bg-gray-50"
      >
        <span className={shownLabel && !disabled ? 'text-gray-900' : 'text-gray-400'}>{shownLabel || placeholder}</span>
        <span aria-hidden className="ml-2 text-gray-400">
          ▾
        </span>
      </button>
      {/* Lets the browser's own "required" check work on this field. */}
      {required && (
        <input
          tabIndex={-1}
          aria-hidden
          required
          value={value}
          onChange={() => {}}
          onFocus={openList}
          className="pointer-events-none absolute bottom-0 left-0 h-px w-full opacity-0"
        />
      )}
      {open && (
        <div className="absolute z-20 mt-1 w-full rounded-md border border-gray-200 bg-white shadow-lg">
          <input
            ref={search}
            value={query}
            onChange={(e) => {
              setQuery(e.target.value)
              setActive(0)
            }}
            onKeyDown={onKey}
            maxLength={100}
            placeholder="Cari…"
            aria-label={`Cari ${label.toLowerCase()}`}
            aria-controls={listId}
            className="block w-full border-b border-gray-200 px-3 py-2 text-sm outline-none"
          />
          <ul id={listId} role="listbox" className="max-h-60 overflow-auto py-1">
            {loading && <li className="px-3 py-2 text-gray-500">Memuat…</li>}
            {!loading && rows.length === 0 && <li className="px-3 py-2 text-gray-500">{q ? 'Tidak ada yang cocok.' : emptyText}</li>}
            {rows.map((o, i) => (
              <li
                key={`${i}-${o.value}`}
                role="option"
                aria-selected={o.value === value}
                onMouseDown={(e) => e.preventDefault()}
                onMouseEnter={() => setActive(i)}
                onClick={() => pick(o.value)}
                className={`cursor-pointer px-3 py-2 ${i === active ? 'bg-sky-50' : ''} ${o.value === value ? 'font-medium text-sky-800' : 'text-gray-900'}`}
              >
                {o.custom ? (
                  <span>
                    Pakai “{o.label}” <span className="text-xs text-gray-500">(tidak ada di daftar)</span>
                  </span>
                ) : (
                  o.label
                )}
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  )
}
