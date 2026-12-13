# Hasil pemindaian kerentanan dependensi

Dijalankan pada 13-12-2026 20:49 WIB, dari commit `469235c`, terhadap berkas kunci `backend/uv.lock` dan `frontend/package-lock.json`.

| Alat | Cakupan | Hasil |
|---|---|---|
| pip-audit 2.10.1 | Semua paket Python di lingkungan proyek (produksi dan pengembangan) | Tidak ada kerentanan yang diketahui |
| pip-audit | Paket produksi saja (`uv export --no-dev`) | Tidak ada kerentanan yang diketahui |
| npm audit (npm 11.4.0) | Semua paket konsol, termasuk alat build | 0 kerentanan |

## Server (Python)

Lingkungan lengkap:

```text
$ cd backend
$ uv run pip-audit
No known vulnerabilities found
```

Paket produksi saja:

```text
$ uv export --frozen --no-dev --no-hashes --format requirements-txt > requirements-prod.txt
$ uv run pip-audit -r requirements-prod.txt --disable-pip --no-deps
No known vulnerabilities found
```

## Konsol (npm)

```text
$ cd frontend
$ npm audit
found 0 vulnerabilities
```

Ringkasan dari `npm audit --json`:

```json
{
  "vulnerabilities": {
    "info": 0,
    "low": 0,
    "moderate": 0,
    "high": 0,
    "critical": 0,
    "total": 0
  },
  "dependencies": {
    "prod": 12,
    "dev": 118,
    "optional": 86,
    "peer": 0,
    "peerOptional": 0,
    "total": 129
  }
}
```

## Menjalankan ulang

```sh
cd backend && uv run pip-audit
cd frontend && npm audit
```
