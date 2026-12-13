import { useState } from 'react'
import { Button } from './ui'

/** Copies text to the clipboard; if the browser blocks it, says how to copy by hand. */
export default function CopyButton({ text, label = 'Salin' }: { text: string; label?: string }) {
  const [state, setState] = useState<'idle' | 'done' | 'failed'>('idle')
  async function copy() {
    try {
      await navigator.clipboard.writeText(text)
      setState('done')
    } catch {
      setState('failed')
    }
    setTimeout(() => setState('idle'), 2500)
  }
  return (
    <Button icon={state === 'done' ? 'check' : 'copy'} onClick={copy}>
      {state === 'done' ? 'Tersalin' : state === 'failed' ? 'Gagal, salin manual' : label}
    </Button>
  )
}
