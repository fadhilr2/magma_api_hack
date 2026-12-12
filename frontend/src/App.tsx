import { Route, Routes } from 'react-router'
import { RequireAuth, RequireRole } from './auth/guards'
import Health from './pages/Health'
import Layout from './pages/Layout'
import Login from './pages/Login'
import Placeholder from './pages/Placeholder'

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route
        element={
          <RequireAuth>
            <Layout />
          </RequireAuth>
        }
      >
        <Route index element={<Placeholder title="Kotak masuk" phase="FE2" what="Daftar draf peringatan." />} />
        <Route path="drafts/:id" element={<Placeholder title="Draf" phase="FE2" what="Isi draf dan alur persetujuan." />} />
        <Route
          path="simulation"
          element={
            <RequireRole role="operator">
              <Placeholder title="Simulasi" phase="FE2" what="Putar ulang kejadian MAGMA sebagai latihan." />
            </RequireRole>
          }
        />
        <Route path="villages" element={<Placeholder title="Desa" phase="FE4" what="Pos desa dan zona bahayanya." />} />
        <Route path="area" element={<Placeholder title="Wilayah" phase="FE4" what="Provinsi, kabupaten dan gunung api yang dipantau." />} />
        <Route path="health" element={<Health />} />
        <Route path="*" element={<Placeholder title="Halaman tidak ditemukan" phase="-" what="Periksa alamatnya." />} />
      </Route>
    </Routes>
  )
}
