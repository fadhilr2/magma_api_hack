import { type FormEvent, useState } from 'react'
import { Link } from 'react-router'
import { messageFor } from '../api/client'
import { type AreaInput, useArea, useCities, useProvinces, useSaveArea, useVolcanoes } from '../api/setup'
import type { Area as AreaT, Volcano } from '../api/types'
import { useMe } from '../auth/session'
import SearchSelect from '../components/SearchSelect'
import { Button, ErrorLine, PageTitle } from '../components/ui'
import { LEVEL_TERM, formatTime } from '../lib/format'

const input = 'mt-1 block w-full rounded-md border border-gray-300 px-3 py-2 text-sm'

export default function Area() {
  const role = useMe().data!.role
  const area = useArea()
  return (
    <>
      <PageTitle icon="pin">Wilayah</PageTitle>
      <p className="mb-4 max-w-2xl text-sm text-gray-600">
        Wilayah kerja BPBD dan gunung api yang dipantau. Perubahan berlaku untuk draf baru dan pemantauan berikutnya; draf yang sudah ada tidak berubah.
      </p>
      {area.isPending && <p className="text-gray-500">Memuat…</p>}
      {area.isError && <ErrorLine>{messageFor(area.error)}</ErrorLine>}
      {area.data && !area.data.configured && (
        <p className="mb-4 max-w-2xl rounded-md bg-amber-50 px-3 py-2 text-sm text-amber-900">
          {role === 'operator'
            ? 'Wilayah belum diatur. Pilih provinsi, kabupaten/kota dan gunung api yang dipantau, lalu simpan.'
            : 'Wilayah belum diatur oleh operator.'}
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
  const [showOutside, setShowOutside] = useState(false)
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
  const province = form.province_id
  const provinceName = provinces.data?.find((p) => p.id === province)?.name
  // In the chosen province by MAGMA's own province text; regencies are too incomplete to match.
  const inProvince = (v: Volcano) => !province || v.province_ids.includes(province)
  const matches = (v: Volcano) => !f || v.name.toLowerCase().includes(f) || v.code.toLowerCase().includes(f)
  const byChosenThenName = (a: Volcano, b: Volcano) =>
    Number(chosen.has(b.code)) - Number(chosen.has(a.code)) || a.name.localeCompare(b.name)
  const all = volcanoes.data ?? []
  // Chosen volcanoes always show; a search looks through every volcano.
  const list = all.filter((v) => chosen.has(v.code) || (matches(v) && (inProvince(v) || f !== ''))).sort(byChosenThenName)
  const outside = f ? [] : all.filter((v) => !chosen.has(v.code) && !inProvince(v)).sort(byChosenThenName)

  function submit(e: FormEvent) {
    e.preventDefault()
    save.mutate(form)
  }

  return (
    <form onSubmit={submit} className="max-w-2xl space-y-5 rounded-lg border border-gray-200 bg-white p-4">
      <div className="grid gap-4 sm:grid-cols-2">
        <div className="text-sm">
          <SearchSelect
            label="Provinsi"
            required
            allowCustom={false}
            value={form.province_id}
            options={provinces.data?.map((p) => ({ value: p.id, label: p.name })) ?? []}
            onChange={(id) => {
              save.reset()
              setForm((x) => ({ ...x, province_id: id, city_id: x.province_id === id ? x.city_id : '' }))
            }}
            loading={provinces.isPending}
            disabled={!provinces.data}
            placeholder={provinces.isPending ? 'Memuat…' : 'Pilih provinsi'}
          />
        </div>
        <div className="text-sm">
          <SearchSelect
            label="Kabupaten/Kota"
            required
            allowCustom={false}
            value={form.city_id}
            options={cities.data?.map((c) => ({ value: c.id, label: c.name })) ?? []}
            onChange={(id) => set('city_id', id)}
            loading={cities.isPending}
            disabled={!cities.data}
            placeholder={!form.province_id ? 'Pilih provinsi dulu' : cities.isPending ? 'Memuat…' : 'Pilih kabupaten/kota'}
          />
        </div>
      </div>
      {(provinces.isError || cities.isError) && <ErrorLine>{messageFor(provinces.error ?? cities.error)}</ErrorLine>}

      <fieldset className="text-sm">
        <legend className="text-gray-700">Gunung api dipantau ({form.volcano_codes.length})</legend>
        <input placeholder="Cari nama atau kode, mis. Merapi / MER" value={filter} onChange={(e) => setFilter(e.target.value)} className={input} />
        {volcanoes.isError && <ErrorLine>{messageFor(volcanoes.error)}</ErrorLine>}
        {province && !f && (
          <p className="mt-2 text-xs text-gray-500">
            Gunung api di provinsi {provinceName ?? 'terpilih'} (menurut data MAGMA), ditambah yang sudah dipilih.
          </p>
        )}
        <ul className="mt-2 max-h-64 divide-y divide-gray-100 overflow-auto rounded-md border border-gray-200">
          {volcanoes.isPending && <li className="px-3 py-2 text-gray-500">Memuat…</li>}
          {volcanoes.isSuccess && list.length === 0 && (
            <li className="px-3 py-2 text-gray-500">{f ? 'Tidak ada yang cocok.' : 'Tidak ada gunung api di provinsi ini menurut MAGMA.'}</li>
          )}
          {list.map((v) => (
            <VolcanoRow key={v.code} v={v} checked={chosen.has(v.code)} outside={!inProvince(v)} onToggle={toggle} />
          ))}
        </ul>
        {province && outside.length > 0 && (
          <div className="mt-2">
            <button type="button" onClick={() => setShowOutside((x) => !x)} className="text-sm text-blue-700 hover:underline">
              {showOutside ? 'Sembunyikan' : 'Tampilkan'} gunung api di luar provinsi ({outside.length})
            </button>
            {showOutside && (
              <ul className="mt-2 max-h-64 divide-y divide-gray-100 overflow-auto rounded-md border border-gray-200">
                {outside.map((v) => (
                  <VolcanoRow key={v.code} v={v} checked={false} outside onToggle={toggle} />
                ))}
              </ul>
            )}
          </div>
        )}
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
          <span className="text-xs text-gray-500">Draf gempa diberi catatan jika episentrum lebih jauh dari ini dari semua desa.</span>
        </label>
      </div>

      <div className="flex flex-wrap items-center gap-3">
        <Button type="submit" variant="primary" icon="save" disabled={save.isPending || form.volcano_codes.length === 0}>
          {save.isPending ? 'Menyimpan…' : 'Simpan'}
        </Button>
        {form.volcano_codes.length === 0 && <span className="text-sm text-amber-700">Pilih minimal satu gunung api.</span>}
        {save.isSuccess && (
          <span className="text-sm text-green-700">
            Tersimpan.{' '}
            <Link to="/villages" className="font-medium text-sky-700 hover:underline">
              Lanjut ke Desa →
            </Link>
          </span>
        )}
      </div>
      {save.isError && <ErrorLine>{messageFor(save.error)}</ErrorLine>}
    </form>
  )
}

function VolcanoRow({ v, checked, outside, onToggle }: {
  v: Volcano
  checked: boolean
  outside: boolean
  onToggle: (code: string, on: boolean) => void
}) {
  return (
    <li>
      <label className="flex items-center gap-2 px-3 py-2 hover:bg-gray-50">
        <input type="checkbox" checked={checked} onChange={(e) => onToggle(v.code, e.target.checked)} />
        <span className="text-gray-900">{v.name}</span>
        <span className="text-gray-500">({v.code})</span>
        {outside && v.province && <span className="truncate text-xs text-gray-400">{v.province}</span>}
        <span className={`ml-auto shrink-0 text-xs ${(v.level ?? 0) >= 3 ? 'font-medium text-red-700' : 'text-gray-500'}`}>
          {LEVEL_TERM[v.level ?? 0] ?? '-'}
        </span>
      </label>
    </li>
  )
}
