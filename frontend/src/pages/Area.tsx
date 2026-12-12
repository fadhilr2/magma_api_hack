import { type FormEvent, useState } from 'react'
import { messageFor } from '../api/client'
import { type AreaInput, useArea, useCities, useProvinces, useSaveArea, useVolcanoes } from '../api/setup'
import type { Area as AreaT, Volcano } from '../api/types'
import { useMe } from '../auth/session'
import { Button, ErrorLine, PageTitle } from '../components/ui'
import { LEVEL_TERM, formatTime } from '../lib/format'

const input = 'mt-1 block w-full rounded-md border border-gray-300 px-3 py-2 text-sm'

export default function Area() {
  const role = useMe().data!.role
  const area = useArea()
  return (
    <>
      <PageTitle>Wilayah</PageTitle>
      <p className="mb-4 max-w-2xl text-sm text-gray-600">
        Wilayah kerja BPBD dan gunung api yang dipantau. Perubahan berlaku untuk draf baru dan pemantauan berikutnya; draf yang sudah ada tidak berubah.
      </p>
      {area.isPending && <p className="text-gray-500">Memuat…</p>}
      {area.isError && <ErrorLine>{messageFor(area.error)}</ErrorLine>}
      {area.data && !area.data.configured && (
        <p className="mb-4 rounded-md bg-amber-50 px-3 py-2 text-sm text-amber-900">
          Wilayah belum diatur. Sementara ini gunung yang dipantau diambil dari <code>WATCH_VOLCANO_CODES</code> di .env:{' '}
          {area.data.volcano_codes.join(', ') || '-'}.
        </p>
      )}
      {/* The form starts from the saved area; after a save it already holds what was saved. */}
      {area.data && (role === 'operator' ? <AreaForm area={area.data} /> : <AreaView area={area.data} />)}
    </>
  )
}

function AreaView({ area }: { area: AreaT }) {
  const volcanoes = useVolcanoes()
  const names = new Map((volcanoes.data ?? []).map((v) => [v.code, v.name]))
  return (
    <dl className="grid max-w-2xl grid-cols-[12rem_1fr] gap-x-4 gap-y-2 rounded-lg border border-gray-200 bg-white p-4 text-sm">
      <dt className="text-gray-500">Provinsi</dt>
      <dd>{area.province_name ?? '-'}</dd>
      <dt className="text-gray-500">Kabupaten/Kota</dt>
      <dd>{area.city_name ?? '-'}</dd>
      <dt className="text-gray-500">Gunung api dipantau</dt>
      <dd>{area.volcano_codes.map((c) => (names.get(c) ? `${names.get(c)} (${c})` : c)).join(', ') || '-'}</dd>
      <dt className="text-gray-500">Kontak Pusdalops</dt>
      <dd>{area.pusdalops_contact || '-'}</dd>
      <dt className="text-gray-500">Radius gempa</dt>
      <dd>{area.eq_radius_km} km</dd>
      <dt className="text-gray-500">Terakhir diubah</dt>
      <dd>{formatTime(area.updated_at)}</dd>
    </dl>
  )
}

function AreaForm({ area }: { area: AreaT }) {
  const [form, setForm] = useState<AreaInput>({
    province_id: area.province_id ?? '',
    city_id: area.city_id ?? '',
    volcano_codes: area.volcano_codes,
    eq_radius_km: area.eq_radius_km,
    pusdalops_contact: area.pusdalops_contact,
  })
  const [filter, setFilter] = useState('')
  const provinces = useProvinces()
  const cities = useCities(form.province_id || null)
  const volcanoes = useVolcanoes()
  const save = useSaveArea()
  const set = <K extends keyof AreaInput>(k: K, v: AreaInput[K]) => {
    save.reset()
    setForm((f) => ({ ...f, [k]: v }))
  }

  const chosen = new Set(form.volcano_codes)
  const toggle = (code: string, on: boolean) =>
    set('volcano_codes', on ? [...form.volcano_codes, code] : form.volcano_codes.filter((c) => c !== code))
  const f = filter.trim().toLowerCase()
  const list = [...(volcanoes.data ?? [])]
    .filter((v) => !f || chosen.has(v.code) || v.name.toLowerCase().includes(f) || v.code.toLowerCase().includes(f))
    .sort((a, b) => Number(chosen.has(b.code)) - Number(chosen.has(a.code)) || a.name.localeCompare(b.name))

  function submit(e: FormEvent) {
    e.preventDefault()
    save.mutate(form)
  }

  return (
    <form onSubmit={submit} className="max-w-2xl space-y-5 rounded-lg border border-gray-200 bg-white p-4">
      <div className="grid gap-4 sm:grid-cols-2">
        <label className="block text-sm">
          <span className="text-gray-700">Provinsi</span>
          <select
            required
            value={form.province_id}
            onChange={(e) => setForm((x) => ({ ...x, province_id: e.target.value, city_id: '' }))}
            className={input}
            disabled={!provinces.data}
          >
            <option value="">{provinces.isPending ? 'Memuat…' : 'Pilih provinsi'}</option>
            {provinces.data?.map((p) => (
              <option key={p.id} value={p.id}>
                {p.name}
              </option>
            ))}
          </select>
        </label>
        <label className="block text-sm">
          <span className="text-gray-700">Kabupaten/Kota</span>
          <select required value={form.city_id} onChange={(e) => set('city_id', e.target.value)} className={input} disabled={!cities.data}>
            <option value="">{!form.province_id ? 'Pilih provinsi dulu' : cities.isPending ? 'Memuat…' : 'Pilih kabupaten/kota'}</option>
            {cities.data?.map((c) => (
              <option key={c.id} value={c.id}>
                {c.name}
              </option>
            ))}
          </select>
        </label>
      </div>
      {(provinces.isError || cities.isError) && <ErrorLine>{messageFor(provinces.error ?? cities.error)}</ErrorLine>}

      <fieldset className="text-sm">
        <legend className="text-gray-700">Gunung api dipantau ({form.volcano_codes.length})</legend>
        <input placeholder="Cari nama atau kode, mis. Merapi / MER" value={filter} onChange={(e) => setFilter(e.target.value)} className={input} />
        {volcanoes.isError && <ErrorLine>{messageFor(volcanoes.error)}</ErrorLine>}
        <ul className="mt-2 max-h-64 divide-y divide-gray-100 overflow-auto rounded-md border border-gray-200">
          {volcanoes.isPending && <li className="px-3 py-2 text-gray-500">Memuat…</li>}
          {list.map((v: Volcano) => (
            <li key={v.code}>
              <label className="flex items-center gap-2 px-3 py-2 hover:bg-gray-50">
                <input type="checkbox" checked={chosen.has(v.code)} onChange={(e) => toggle(v.code, e.target.checked)} />
                <span className="text-gray-900">{v.name}</span>
                <span className="text-gray-500">({v.code})</span>
                <span className={`ml-auto text-xs ${(v.level ?? 0) >= 3 ? 'font-medium text-red-700' : 'text-gray-500'}`}>
                  {LEVEL_TERM[v.level ?? 0] ?? '-'}
                </span>
              </label>
            </li>
          ))}
        </ul>
      </fieldset>

      <div className="grid gap-4 sm:grid-cols-[1fr_10rem]">
        <label className="block text-sm">
          <span className="text-gray-700">Kontak Pusdalops</span>
          <input
            value={form.pusdalops_contact}
            onChange={(e) => set('pusdalops_contact', e.target.value)}
            maxLength={200}
            placeholder="mis. Pusdalops BPBD Kab. Magelang, (0293) 000000"
            className={input}
          />
          <span className="text-xs text-gray-500">Dicantumkan di setiap pesan baru.</span>
        </label>
        <label className="block text-sm">
          <span className="text-gray-700">Radius gempa (km)</span>
          <input
            type="number"
            min={1}
            max={500}
            step="any"
            required
            value={form.eq_radius_km}
            onChange={(e) => set('eq_radius_km', Number(e.target.value))}
            className={input}
          />
          <span className="text-xs text-gray-500">Untuk pemantauan gempa (tahap berikut).</span>
        </label>
      </div>

      <div className="flex flex-wrap items-center gap-3">
        <Button type="submit" variant="primary" disabled={save.isPending || form.volcano_codes.length === 0}>
          {save.isPending ? 'Menyimpan…' : 'Simpan'}
        </Button>
        {form.volcano_codes.length === 0 && <span className="text-sm text-amber-700">Pilih minimal satu gunung api.</span>}
        {save.isSuccess && <span className="text-sm text-green-700">Tersimpan.</span>}
      </div>
      {save.isError && <ErrorLine>{messageFor(save.error)}</ErrorLine>}
    </form>
  )
}
