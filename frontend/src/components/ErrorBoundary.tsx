import { Component, type ReactNode } from 'react'

/** A screen that throws while rendering shows this instead of a blank page. Give it key={pathname} to clear on navigation. */
export default class ErrorBoundary extends Component<{ children: ReactNode }, { error: Error | null }> {
  state = { error: null as Error | null }

  static getDerivedStateFromError(error: Error) {
    return { error }
  }

  render() {
    if (!this.state.error) return this.props.children
    return (
      <div role="alert" className="rounded-md bg-red-50 px-4 py-3 text-sm text-red-800">
        <p className="font-medium">Halaman ini gagal ditampilkan.</p>
        <p className="mt-1">Coba muat ulang. Jika tetap gagal, laporkan pesan berikut:</p>
        <pre className="mt-2 text-xs break-words whitespace-pre-wrap">{this.state.error.message}</pre>
      </div>
    )
  }
}
