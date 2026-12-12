import { Route, Routes } from 'react-router'
import { RequireAuth, RequireRole } from './auth/guards'
import Area from './pages/Area'
import DraftView from './pages/DraftView'
import Health from './pages/Health'
import Inbox from './pages/Inbox'
import Layout from './pages/Layout'
import Login from './pages/Login'
import Placeholder from './pages/Placeholder'
import Simulation from './pages/Simulation'
import Villages from './pages/Villages'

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
        <Route path="villages" element={<Villages />} />
        <Route path="area" element={<Area />} />
        <Route path="health" element={<Health />} />
        <Route path="*" element={<Placeholder title="Halaman tidak ditemukan" phase="-" what="Periksa alamatnya." />} />
      </Route>
    </Routes>
  )
}
