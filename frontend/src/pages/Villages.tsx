import { type FormEvent, useState } from 'react'
import { Link } from 'react-router'
import { messageFor } from '../api/client'
import { useArea, useCities, useDesa, useDistricts, useProvinces, useVillageAction, useVillages } from '../api/setup'
import type { Village, VillageFields } from '../api/types'
import { useMe } from '../auth/session'
import { Button, ErrorLine, PageTitle } from '../components/ui'
import SearchSelect from '../components/SearchSelect'
import ZoneChips from '../components/ZoneChips'
import { formatTime } from '../lib/format'

// Same limits as the backend (localise/service.py LAT_RANGE, LNG_RANGE): Indonesia only.
const LAT: [number, number] = [-11.5, 6.5]
const LNG: [number, number] = [94.5, 141.5]
const input = 'mt-1 block w-full rounded-md border border-gray-300 px-3 py-2 text-sm'

type Notice = { name: string; warnings: string[] } | null

export default function Villages() {
  const operator = useMe().data!.role === 'operator'
  const [showInactive, setShowInactive] = useState(false)
  const [editing, setEditing] = useState<number | 'new' | null>(null)
  const [notice, setNotice] = useState<Notice>(null)
  const villages = useVillages(showInactive)
  const area = useArea()

  const done = (v: Village) => {
    setEditing(null)
    setNotice({ name: v.name, warnings: v.warnings ?? [] })
  }

  return (
    <>
      <PageTitle
        icon="home"
        aside={
          operator &&
          editing !== 'new' && (
            <Button variant="primary" icon="plus" onClick={() => (setEditing('new'), setNotice(null))}>
              Tambah desa
            </Button>
          )
        }
      >
        Desa
      </PageTitle>
      <p className="mb-4 max-w-2xl text-sm text-gray-600">
        Pos desa/kelurahan penerima peringatan. Zona bahaya tiap titik diambil dari MAGMA saat disimpan. Desa disalin ke setiap draf baru; draf yang
        sudah ada memakai daftar lamanya sampai dibangun ulang.
      </p>

      {area.data && !area.data.configured && (
        <p className="mb-4 max-w-2xl rounded-md bg-amber-50 px-3 py-2 text-sm text-amber-900">
          {operator ? 'Simpan Wilayah dulu' : 'Wilayah belum diatur oleh operator'}: kabupaten/kota di sana menentukan daftar kecamatan dan desa di
          halaman ini.{' '}
          <Link to="/area" className="font-medium text-sky-700 hover:underline">
            Ke Wilayah →
          </Link>
        </p>
      )}

      {notice && (
        <div className={`mb-4 rounded-md px-3 py-2 text-sm ${notice.warnings.length ? 'bg-amber-50 text-amber-900' : 'bg-green-50 text-green-800'}`}>
          <b>{notice.name}</b> tersimpan.
          {notice.warnings.map((w) => (
            <div key={w}>{w}</div>
          ))}
        </div>
      )}

      {editing === 'new' && <VillageForm onDone={done} onCancel={() => setEditing(null)} />}

      <label className="mb-2 flex items-center gap-2 text-sm text-gray-700">
        <input type="checkbox" checked={showInactive} onChange={(e) => setShowInactive(e.target.checked)} />
        Tampilkan desa nonaktif
      </label>
      {villages.isPending && <p className="text-gray-500">Memuat…</p>}
      {villages.isError && <ErrorLine>{messageFor(villages.error)}</ErrorLine>}
      {villages.data?.length === 0 && (
        <p className="rounded-lg border border-dashed border-gray-300 bg-white p-6 text-center text-gray-500">
          Belum ada desa.{operator && ' Tambahkan pos desa dengan koordinatnya.'}
        </p>
      )}
      {!!villages.data?.length && (
        <ul className="divide-y divide-gray-200 rounded-lg border border-gray-200 bg-white">
          {villages.data.map((v) =>
            editing === v.id ? (
              <li key={v.id} className="p-3">
                <VillageForm village={v} onDone={done} onCancel={() => setEditing(null)} />
              </li>
            ) : (
              <Row key={v.id} v={v} operator={operator} onEdit={() => (setEditing(v.id), setNotice(null))} onDone={done} />
            ),
          )}
        </ul>
      )}
    </>
  )
}

function Row({ v, operator, onEdit, onDone }: { v: Village; operator: boolean; onEdit: () => void; onDone: (v: Village) => void }) {
  const action = useVillageAction()
  const [confirm, setConfirm] = useState(false)
  const osm = `https://www.openstreetmap.org/?mlat=${v.lat}&mlon=${v.lng}#map=15/${v.lat}/${v.lng}`

  return (
    <li className={`px-4 py-3 ${v.active ? '' : 'bg-gray-50 opacity-70'}`}>
      <div className="flex flex-wrap items-start gap-3">
        <div className="min-w-0 flex-1">
          <div className="flex flex-wrap items-center gap-2">
            <span className="font-medium text-gray-900">{v.name}</span>
            {v.kecamatan && <span className="text-sm text-gray-500">Kec. {v.kecamatan}</span>}
            {!v.active && <span className="rounded bg-gray-200 px-1.5 py-0.5 text-xs text-gray-600">nonaktif</span>}
          </div>
          <div className="mt-1">
            {v.zones ? <ZoneChips zones={v.zones} /> : <span className="text-xs text-gray-500">Zona belum diambil</span>}
          </div>
          {v.zones_error && <div className="mt-1 text-xs text-amber-700">Gagal mengambil zona: {v.zones_error}</div>}
          <div className="mt-1 text-xs text-gray-500">
            <a href={osm} target="_blank" rel="noreferrer" className="text-sky-700 underline">
              {v.lat}, {v.lng}
            </a>
            {v.zones?.kab_kota && ` · ${v.zones.kab_kota}`}
            {v.contact_label && ` · ${v.contact_label}`}
            {v.zones_fetched_at && ` · zona diambil ${formatTime(v.zones_fetched_at)}`}
          </div>
        </div>
        {operator && v.active && (
          <div className="flex flex-wrap gap-2">
            <Button icon="edit" onClick={onEdit} disabled={action.isPending}>
              Ubah
            </Button>
            <Button icon="refresh" onClick={() => action.mutate({ type: 'refresh', id: v.id }, { onSuccess: onDone })} disabled={action.isPending}>
              {action.isPending && action.variables?.type === 'refresh' ? 'Memperbarui…' : 'Perbarui zona'}
            </Button>
            <Button icon="ban" onClick={() => setConfirm(true)} disabled={action.isPending}>
              Nonaktifkan
            </Button>
          </div>
        )}
      </div>
      {confirm && (
        <div className="mt-3 flex flex-wrap items-center gap-2 border-t border-gray-100 pt-3 text-sm">
          <span className="text-gray-800">Nonaktifkan {v.name}? Draf baru tidak menyertakannya; pesan yang sudah terkirim tetap tercatat.</span>
          <Button variant="danger" icon="ban" disabled={action.isPending} onClick={() => action.mutate({ type: 'deactivate', id: v.id }, { onSuccess: () => setConfirm(false) })}>
            Ya, nonaktifkan
          </Button>
          <Button icon="close" onClick={() => setConfirm(false)}>Batal</Button>
        </div>
      )}
      {action.isError && (
        <div className="mt-2">
          <ErrorLine>{messageFor(action.error)}</ErrorLine>
        </div>
      )}
    </li>
  )
}

/** Coordinates as typed: "-7.54" or a pasted "-7.5407, 110.4457" (as copied from a map). */
function VillageForm({ village, onDone, onCancel }: { village?: Village; onDone: (v: Village) => void; onCancel: () => void }) {
  const action = useVillageAction()
  const [f, setF] = useState({
    name: village?.name ?? '',
    kecamatan: village?.kecamatan ?? '',
    lat: village ? String(village.lat) : '',
    lng: village ? String(village.lng) : '',
    contact_label: village?.contact_label ?? '',
  })
  const set = (k: keyof typeof f, v: string) => setF((x) => ({ ...x, [k]: v }))

  function setLat(text: string) {
    const pair = text.split(/[,\s]+/).filter(Boolean)
    if (pair.length === 2 && pair.every((p) => !Number.isNaN(Number(p)))) setF((x) => ({ ...x, lat: pair[0], lng: pair[1] }))
    else set('lat', text)
  }

  const lat = Number(f.lat)
  const lng = Number(f.lng)
  const latBad = f.lat !== '' && (Number.isNaN(lat) || lat < LAT[0] || lat > LAT[1])
  const lngBad = f.lng !== '' && (Number.isNaN(lng) || lng < LNG[0] || lng > LNG[1])

  function submit(e: FormEvent) {
    e.preventDefault()
    const fields: VillageFields = { name: f.name.trim(), kecamatan: f.kecamatan.trim(), lat, lng, contact_label: f.contact_label.trim() }
    if (!village) return action.mutate({ type: 'create', fields }, { onSuccess: onDone })
    const changed = Object.fromEntries(
      (Object.keys(fields) as (keyof VillageFields)[]).filter((k) => fields[k] !== village[k]).map((k) => [k, fields[k]]),
    ) as Partial<VillageFields>
    if (Object.keys(changed).length === 0) return onCancel()
    action.mutate({ type: 'update', id: village.id, fields: changed }, { onSuccess: onDone })
  }

  return (
    <form onSubmit={submit} className="mb-4 space-y-3 rounded-lg border border-sky-200 bg-white p-4">
      <h2 className="font-semibold text-gray-900">{village ? `Ubah ${village.name}` : 'Tambah desa'}</h2>
      <div className="grid gap-3 sm:grid-cols-2">
        <PlaceFields
          name={f.name}
          kecamatan={f.kecamatan}
          onName={(v) => set('name', v)}
          onKecamatan={(v) => set('kecamatan', v)}
          onPoint={(lat, lng) => setF((x) => ({ ...x, lat: String(lat), lng: String(lng) }))}
        />
        <label className="block text-sm">
          <span className="text-gray-700">Lintang (latitude)</span>
          <input required inputMode="decimal" placeholder="-7.5407" value={f.lat} onChange={(e) => setLat(e.target.value)} className={input} />
          {latBad ? (
            <span className="text-xs text-red-700">
              Harus antara {LAT[0]} dan {LAT[1]} (wilayah Indonesia).
            </span>
          ) : (
            <span className="text-xs text-gray-500">Boleh tempel "lintang, bujur" dari peta, mis. -7.5407, 110.4457.</span>
          )}
        </label>
        <label className="block text-sm">
          <span className="text-gray-700">Bujur (longitude)</span>
          <input required inputMode="decimal" placeholder="110.4457" value={f.lng} onChange={(e) => set('lng', e.target.value)} className={input} />
          {lngBad && (
            <span className="text-xs text-red-700">
              Harus antara {LNG[0]} dan {LNG[1]} (wilayah Indonesia).
            </span>
          )}
        </label>
        <label className="block text-sm sm:col-span-2">
          <span className="text-gray-700">Kontak di desa</span>
          <input
            maxLength={100}
            placeholder="mis. Kasi Trantib Desa"
            value={f.contact_label}
            onChange={(e) => set('contact_label', e.target.value)}
            className={input}
          />
          <span className="text-xs text-gray-500">Jabatan, bukan nomor telepon.</span>
        </label>
      </div>
      <div className="flex flex-wrap items-center gap-2">
        <Button type="submit" variant="primary" icon="save" disabled={action.isPending || latBad || lngBad}>
          {action.isPending ? 'Menyimpan dan mengambil zona…' : 'Simpan'}
        </Button>
        <Button icon="close" onClick={onCancel} disabled={action.isPending}>
          Batal
        </Button>
      </div>
      {action.isError && <ErrorLine>{messageFor(action.error)}</ErrorLine>}
    </form>
  )
}


/** MAGMA names are upper case: "NGLUWAR" -> "Ngluwar", "MUNGKID (KOTA)" -> "Mungkid (Kota)". */
const titleCase = (s: string) => s.toLowerCase().replace(/(^|[\s(\-/])(\p{L})/gu, (_, sep: string, ch: string) => sep + ch.toUpperCase())

/**
 * Kecamatan and desa, each a searchable list with free text still allowed.
 * Kecamatan: MAGMA's list for the saved regency, or another regency when the
 * effect reaches past it. Desa: from emsifa for the chosen kecamatan; picking one
 * fills in its centre point. Without a list, both are typed as before.
 */
function PlaceFields({ name, kecamatan, onName, onKecamatan, onPoint }: {
  name: string
  kecamatan: string
  onName: (v: string) => void
  onKecamatan: (v: string) => void
  onPoint: (lat: number, lng: number) => void
}) {
  const area = useArea().data
  const [outside, setOutside] = useState(false)
  const [provinceId, setProvinceId] = useState('')
  const [cityId, setCityId] = useState('')
  const [filledFrom, setFilledFrom] = useState<string | null>(null)
  const provinces = useProvinces(outside)
  const cities = useCities(outside ? provinceId || null : null)
  const sourceCity = outside ? cityId || null : (area?.city_id ?? null)
  const sourceProvince = outside ? provinceId || null : (area?.province_id ?? null)
  const sourceName = (outside ? cities.data?.find((c) => c.id === cityId)?.name : area?.city_name) ?? null
  const districts = useDistricts(sourceCity)
  const chosenKec = districts.data?.find((d) => d.name === kecamatan.trim().toUpperCase())
  const desa = useDesa(sourceProvince, sourceName, chosenKec?.name ?? null)

  function openOutside() {
    setProvinceId(area?.province_id ?? '')
    setCityId('')
    setOutside(true)
  }

  function pickName(v: string) {
    onName(v)
    const hit = desa.data?.villages.find((x) => x.name.toLowerCase() === v.trim().toLowerCase())
    if (hit && hit.lat !== null && hit.lng !== null) {
      onPoint(hit.lat, hit.lng)
      setFilledFrom(hit.name)
    } else {
      setFilledFrom(null)
    }
  }

  const desaHint = !chosenKec
    ? 'Pilih kecamatan dari daftar untuk melihat desanya, atau ketik manual.'
    : desa.isPending
      ? 'Memuat daftar desa…'
      : desa.isError
        ? 'Daftar desa tidak tersedia saat ini; ketik nama dan koordinat manual.'
        : desa.data.villages.length === 0
          ? 'Desa kecamatan ini tidak ditemukan di data wilayah; ketik manual.'
          : `${desa.data.villages.length} desa di Kec. ${titleCase(chosenKec.name)}. ${desa.data.source}.`

  return (
    <>
      <div className="text-sm">
        <SearchSelect
          label="Kecamatan"
          value={kecamatan}
          options={districts.data?.map((d) => titleCase(d.name)) ?? []}
          onChange={onKecamatan}
          loading={districts.isPending && !!sourceCity}
          placeholder="Pilih kecamatan"
          emptyText="Belum ada daftar; ketik nama kecamatan di kolom cari."
        />
        <span className="text-xs text-gray-500">
          {districts.isPending && sourceCity
            ? 'Memuat daftar kecamatan…'
            : districts.isError
              ? `Daftar kecamatan tidak dapat dimuat: ${messageFor(districts.error)}. Ketik manual.`
              : sourceName
                ? `Daftar kecamatan ${titleCase(sourceName)} (MAGMA).`
                : outside
                  ? 'Pilih provinsi dan kabupaten/kota.'
                  : 'Simpan Wilayah dulu untuk daftar kecamatan, atau ketik manual.'}{' '}
          {outside ? (
            <button type="button" onClick={() => setOutside(false)} className="text-blue-700 hover:underline">
              {area?.city_name ? `Kembali ke ${titleCase(area.city_name)}` : 'Tutup'}
            </button>
          ) : (
            <button type="button" onClick={openOutside} className="text-blue-700 hover:underline">
              Kecamatan di luar kabupaten
            </button>
          )}
        </span>
        {outside && (
          <div className="mt-2 grid gap-2 sm:grid-cols-2">
            <SearchSelect
              label="Provinsi"
              allowCustom={false}
              value={provinceId}
              options={provinces.data?.map((p) => ({ value: p.id, label: p.name })) ?? []}
              onChange={(id) => {
                if (id !== provinceId) setCityId('')
                setProvinceId(id)
              }}
              loading={provinces.isPending}
              disabled={!provinces.data}
              placeholder={provinces.isPending ? 'Memuat…' : 'Pilih provinsi'}
            />
            <SearchSelect
              label="Kabupaten/Kota"
              allowCustom={false}
              value={cityId}
              options={cities.data?.filter((c) => c.id !== area?.city_id).map((c) => ({ value: c.id, label: c.name })) ?? []}
              onChange={setCityId}
              loading={cities.isPending}
              disabled={!cities.data}
              placeholder={!provinceId ? 'Pilih provinsi dulu' : cities.isPending ? 'Memuat…' : 'Pilih kabupaten/kota'}
            />
          </div>
        )}
      </div>
      <div className="text-sm">
        <SearchSelect
          label="Nama desa/kelurahan"
          required
          value={name}
          options={desa.data?.villages.map((v) => v.name) ?? []}
          onChange={pickName}
          loading={!!chosenKec && desa.isPending}
          placeholder="Pilih desa/kelurahan"
          emptyText="Belum ada daftar; ketik nama desa di kolom cari."
        />
        <span className="text-xs text-gray-500">{desaHint}</span>
        {filledFrom && (
          <span className="block text-xs text-amber-700">
            Koordinat diisi dengan titik tengah Desa {filledFrom}. Periksa di peta; ganti jika posnya di tempat lain.
          </span>
        )}
      </div>
    </>
  )
}
