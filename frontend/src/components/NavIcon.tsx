/** Simple line icons for the menu, drawn here: no icon library, no agency logos (C6). */
export type IconName = 'inbox' | 'approve' | 'replay' | 'home' | 'pin' | 'pulse'

const PATHS: Record<IconName, string[]> = {
  // tray with an opening in the middle
  inbox: ['M3 13h5l1.5 3h5L16 13h5', 'M5.5 5h13L21 13v6H3v-6z'],
  // clipboard with a check mark
  approve: ['M9 4h6v3H9z', 'M8 5.5H6v15h12v-15h-2', 'm9 13.5 2 2 4-4'],
  // circular arrow around a play triangle
  replay: ['M4 12a8 8 0 1 0 2.4-5.7', 'M4 4v4h4', 'm10.5 9 4 3-4 3z'],
  // house
  home: ['m3 11 9-7 9 7', 'M5.5 9.5V20h13V9.5', 'M10 20v-5h4v5'],
  // map pin
  pin: ['M12 21s-6.5-5.6-6.5-11a6.5 6.5 0 0 1 13 0c0 5.4-6.5 11-6.5 11z', 'M12 12.5a2.5 2.5 0 1 0 0-5 2.5 2.5 0 0 0 0 5z'],
  // pulse line
  pulse: ['M3 12h4l2.5-6 5 12 2.5-6h4'],
}

export default function NavIcon({ name, className = 'h-4 w-4' }: { name: IconName; className?: string }) {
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
