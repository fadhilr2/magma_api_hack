import { existsSync, readdirSync, readFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { defineConfig, type Plugin } from 'vite'

// Dev: the browser talks only to Vite (same origin), which forwards API calls and
// village receipt pages to the backend, so the session cookie works as in production.
const backend = process.env.BACKEND_URL ?? 'http://localhost:8000'

// The minifier drops the libraries' copyright comments, so the build writes their
// license texts to dist/third-party-licenses.txt (served at /third-party-licenses.txt).
// Only packages whose code is in the bundle are listed.
function thirdPartyLicenses(): Plugin {
  const packageDir = (id: string): string | null => {
    const i = id.lastIndexOf('node_modules')
    if (i < 0) return null
    let dir = dirname(id.slice(0, i) + id.slice(i).split('?')[0])
    while (dir.includes('node_modules') && !existsSync(join(dir, 'package.json'))) dir = dirname(dir)
    // nested package.json files (e.g. {"type":"module"} in a dist folder) have no name
    while (dir.includes('node_modules')) {
      const pkg = JSON.parse(readFileSync(join(dir, 'package.json'), 'utf8'))
      if (pkg.name && pkg.version) return dir
      dir = dirname(dir)
    }
    return null
  }
  return {
    name: 'third-party-licenses',
    apply: 'build',
    generateBundle(_options, bundle) {
      const dirs = new Set<string>()
      for (const out of Object.values(bundle)) {
        if (out.type !== 'chunk') continue
        for (const id of out.moduleIds) {
          const dir = packageDir(id)
          if (dir) dirs.add(dir)
        }
      }
      // Tailwind's base styles are in the CSS bundle
      dirs.add(join(import.meta.dirname, 'node_modules', 'tailwindcss'))
      const entries = [...dirs].map((dir) => {
        const pkg = JSON.parse(readFileSync(join(dir, 'package.json'), 'utf8'))
        const file = readdirSync(dir).find((f) => /^(licen[cs]e|copying)/i.test(f))
        if (!file) this.error(`no license file in ${pkg.name}@${pkg.version}`)
        const text = readFileSync(join(dir, file), 'utf8').trim()
        return { name: `${pkg.name}@${pkg.version}`, license: String(pkg.license ?? ''), text }
      })
      entries.sort((a, b) => a.name.localeCompare(b.name))
      const rule = '-'.repeat(72)
      const source = [
        'Relay Peringatan: third-party software in this console',
        '',
        ...entries.map((e) => `${e.name}  (${e.license})`),
        '',
        ...entries.map((e) => `${rule}\n${e.name}  (${e.license})\n${rule}\n\n${e.text}\n`),
      ].join('\n')
      this.emitFile({ type: 'asset', fileName: 'third-party-licenses.txt', source })
    },
  }
}

export default defineConfig({
  plugins: [react(), tailwindcss(), thirdPartyLicenses()],
  server: {
    proxy: {
      '/api': backend,
      '/r/': backend,
    },
  },
})
