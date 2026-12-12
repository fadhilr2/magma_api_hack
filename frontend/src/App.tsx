import { Route, Routes } from 'react-router'
import { RequireAuth, RequireRole } from './auth/guards'
import DraftView from './pages/DraftView'
import Health from './pages/Health'
import Inbox from './pages/Inbox'
import Layout from './pages/Layout'
import Login from './pages/Login'
import Placeholder from './pages/Placeholder'
import Simulation from './pages/Simulation'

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
        <Route index element={<Inbox />} />
        <Route path="drafts/:id" element={<DraftView />} />
        <Route
          path="simulation"
          element={
            <RequireRole role="operator">
              <Simulation />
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
