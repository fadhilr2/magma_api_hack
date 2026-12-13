import { Link } from 'react-router'
import { PageTitle } from '../components/ui'

/** Any address the console doesn't know. */
export default function NotFound() {
  return (
    <>
      <PageTitle>Halaman tidak ditemukan</PageTitle>
      <p className="text-gray-600">
        Periksa alamatnya, atau{' '}
        <Link to="/" className="font-medium text-sky-700 hover:underline">
          kembali ke beranda
        </Link>
        .
      </p>
    </>
  )
}
