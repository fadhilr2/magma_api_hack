/** Simple line icons for the whole console, drawn here: no icon library, no agency logos (C6). */
const PATHS = {
  // menu
  inbox: ['M3 13h5l1.5 3h5L16 13h5', 'M5.5 5h13L21 13v6H3v-6z'],
  approve: ['M9 4h6v3H9z', 'M8 5.5H6v15h12v-15h-2', 'm9 13.5 2 2 4-4'],
  replay: ['M4 12a8 8 0 1 0 2.4-5.7', 'M4 4v4h4', 'm10.5 9 4 3-4 3z'],
  home: ['m3 11 9-7 9 7', 'M5.5 9.5V20h13V9.5', 'M10 20v-5h4v5'],
  pin: ['M12 21s-6.5-5.6-6.5-11a6.5 6.5 0 0 1 13 0c0 5.4-6.5 11-6.5 11z', 'M12 12.5a2.5 2.5 0 1 0 0-5 2.5 2.5 0 0 0 0 5z'],
  pulse: ['M3 12h4l2.5-6 5 12 2.5-6h4'],
  // actions
  send: ['M21 3 10 14', 'M21 3l-7 18-4-7-7-4z'],
  submit: ['M12 16V4', 'm7 9 5-5 5 5', 'M5 20h14'],
  check: ['m5 12.5 4.5 4.5L19 7.5'],
  undo: ['M9 14 4 9l5-5', 'M4 9h10.5a5.5 5.5 0 0 1 0 11H11'],
  refresh: ['M20 11a8 8 0 0 0-14.3-4.9L4 8', 'M4 4v4h4', 'M4 13a8 8 0 0 0 14.3 4.9L20 16', 'M20 20v-4h-4'],
  save: ['M5 4h11l3 3v13H5z', 'M8 4v5h7V4', 'M8 20v-6h8v6'],
  plus: ['M12 5v14', 'M5 12h14'],
  edit: ['M4 20h4L19 9l-4-4L4 16z', 'm13.5 6.5 4 4'],
  close: ['M6 6l12 12', 'M18 6 6 18'],
  ban: ['M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18z', 'M5.6 5.6l12.8 12.8'],
  search: ['M11 18a7 7 0 1 0 0-14 7 7 0 0 0 0 14z', 'm20 20-4-4'],
  copy: ['M9 9h11v11H9z', 'M5 15H4V4h11v1'],
  login: ['M14 4h5v16h-5', 'M3 12h11', 'm10 8 4 4-4 4'],
  logout: ['M10 4H5v16h5', 'M21 12H10', 'm17 8 4 4-4 4'],
  switch: ['M4 8h14', 'm15 4 4 4-4 4', 'M20 16H6', 'm9 12-4 4 4 4'],
  user: ['M12 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8z', 'M4.5 20a7.5 7.5 0 0 1 15 0'],
  alert: ['M12 3.5 2.5 20h19z', 'M12 10v4.5', 'M12 17.2v.3'],
  // draft tabs
  eye: ['M2.5 12S6 5.5 12 5.5 21.5 12 21.5 12 18 18.5 12 18.5 2.5 12 2.5 12z', 'M12 15a3 3 0 1 0 0-6 3 3 0 0 0 0 6z'],
  megaphone: ['M3 10v4h3l7 4V6L6 10z', 'M16.5 9a4 4 0 0 1 0 6', 'M6 14l1.5 5h2.5l-1.5-5'],
  receipt: ['M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18z', 'm8 12.5 2.8 2.8L16.5 9.5'],
} as const satisfies Record<string, readonly string[]>

export type IconName = keyof typeof PATHS

export default function Icon({ name, className = 'h-4 w-4' }: { name: IconName; className?: string }) {
  return (
    <svg
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth={1.8}
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden
      className={`shrink-0 ${className}`}
    >
      {PATHS[name].map((d) => (
        <path key={d} d={d} />
      ))}
    </svg>
  )
}
