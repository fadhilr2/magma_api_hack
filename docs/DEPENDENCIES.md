# Komponen dan dependensi

Daftar komponen perangkat lunak Relay Peringatan: nama, versi, sumber, dan lisensi. Versi diambil dari berkas kunci (`backend/uv.lock`, `frontend/package-lock.json`) pada 13 Desember 2026.

Semua komponen berlisensi *open source*. Lisensi yang ada: MIT, BSD-2-Clause, BSD-3-Clause, Apache-2.0, MPL-2.0, PSF-2.0, ISC, 0BSD, MIT-0, dan BlueOak-1.0.0.

## Teks lisensi

- **Konsol**: pemampat kode menghapus komentar hak cipta pustaka, jadi `npm run build` menulis teks lisensi setiap paket yang ada di bundel ke `frontend/dist/third-party-licenses.txt` (plugin `thirdPartyLicenses` di `frontend/vite.config.ts`). Aplikasi menyajikannya di `/third-party-licenses.txt`.
- **Server**: setiap paket Python terpasang bersama berkas lisensinya (`*.dist-info/licenses/`) di dalam image Docker.

## Layanan dan data eksternal

| Layanan | Dipakai untuk | Sumber | Ketentuan |
|---|---|---|---|
| API MAGMA Indonesia (PVMBG) | Sumber utama: gunung api, gerakan tanah, gempa bumi, zona bahaya, wilayah, verifikasi | <https://vsi.esdm.go.id/data> | Peraturan MAGMA API Hackathon 2026; atribusi "MAGMA Indonesia, PVMBG" |
| Halaman tingkat aktivitas MAGMA | Tautan penjelasan level di draf | <https://magma.esdm.go.id/v1/gunung-api/tingkat-aktivitas> | Tautan saja |
| emsifa/api-wilayah-indonesia v2 | Daftar desa dan titik tengahnya (MAGMA tidak menyediakan daftar desa) | <https://github.com/emsifa/api-wilayah-indonesia> | MIT |
| OpenStreetMap | Tautan "lihat di peta" untuk titik desa (tidak memuat ubin peta) | <https://www.openstreetmap.org/> | Tautan saja |
| WhatsApp (`wa.me`) | Tautan "Buka WhatsApp" berisi pesan yang sudah disusun | <https://wa.me/> | Tautan saja |

## Runtime dan penerapan

| Komponen | Versi | Lisensi | Sumber |
|---|---|---|---|
| Python | 3.12 | PSF-2.0 | <https://www.python.org/> |
| SQLite (bawaan Python) | 3.x | Domain publik | <https://sqlite.org/> |
| Node.js (hanya untuk build konsol) | 24 | MIT | <https://nodejs.org/> |
| uv | 0.11.13 | MIT OR Apache-2.0 | <https://github.com/astral-sh/uv> |
| Image dasar Docker `python:3.12-slim`, `node:24-slim` | - | Lisensi masing-masing proyek | <https://hub.docker.com/_/python>, <https://hub.docker.com/_/node> |

## Paket

Paket bertanda **(langsung)** dideklarasikan di `package.json`; paket Python langsung dideklarasikan di `backend/pyproject.toml`. `uvloop` hanya terpasang di Linux (di dalam image Docker).

### Server (Python): produksi

| Paket | Versi | Lisensi | Sumber |
|---|---|---|---|
| annotated-doc | 0.0.7 | MIT | <https://pypi.org/project/annotated-doc/0.0.7/> |
| annotated-types | 0.8.0 | MIT | <https://pypi.org/project/annotated-types/0.8.0/> |
| anyio | 4.16.0 | MIT | <https://pypi.org/project/anyio/4.16.0/> |
| apscheduler | 3.11.3 | MIT | <https://pypi.org/project/apscheduler/3.11.3/> |
| argon2-cffi | 25.1.0 | MIT | <https://pypi.org/project/argon2-cffi/25.1.0/> |
| argon2-cffi-bindings | 26.2.0 | MIT | <https://pypi.org/project/argon2-cffi-bindings/26.2.0/> |
| certifi | 2026.11.20 | MPL-2.0 | <https://pypi.org/project/certifi/2026.11.20/> |
| cffi | 2.1.1 | MIT-0 | <https://pypi.org/project/cffi/2.1.1/> |
| click | 8.5.1 | BSD-3-Clause | <https://pypi.org/project/click/8.5.1/> |
| cryptography | 51.0.1 | Apache-2.0 OR BSD-3-Clause | <https://pypi.org/project/cryptography/51.0.1/> |
| fastapi | 0.167.0 | MIT | <https://pypi.org/project/fastapi/0.167.0/> |
| h11 | 0.16.0 | MIT | <https://pypi.org/project/h11/0.16.0/> |
| httpcore | 1.0.9 | BSD-3-Clause | <https://pypi.org/project/httpcore/1.0.9/> |
| httptools | 0.9.0 | MIT | <https://pypi.org/project/httptools/0.9.0/> |
| httpx | 0.29.0 | BSD-3-Clause | <https://pypi.org/project/httpx/0.29.0/> |
| idna | 3.22 | BSD-3-Clause | <https://pypi.org/project/idna/3.22/> |
| jinja2 | 3.1.6 | BSD-3-Clause | <https://pypi.org/project/jinja2/3.1.6/> |
| markupsafe | 3.0.4 | BSD-3-Clause | <https://pypi.org/project/markupsafe/3.0.4/> |
| nh3 | 0.3.8 | MIT | <https://pypi.org/project/nh3/0.3.8/> |
| opentelemetry-api | 1.46.1 | Apache-2.0 | <https://pypi.org/project/opentelemetry-api/1.46.1/> |
| pycparser | 3.12 | BSD-3-Clause | <https://pypi.org/project/pycparser/3.12/> |
| pydantic | 2.14.4 | MIT | <https://pypi.org/project/pydantic/2.14.4/> |
| pydantic-core | 2.50.5 | MIT | <https://pypi.org/project/pydantic-core/2.50.5/> |
| pydantic-settings | 2.16.4 | MIT | <https://pypi.org/project/pydantic-settings/2.16.4/> |
| python-dotenv | 1.2.4 | BSD-3-Clause | <https://pypi.org/project/python-dotenv/1.2.4/> |
| python-multipart | 0.0.34 | Apache-2.0 | <https://pypi.org/project/python-multipart/0.0.34/> |
| pyyaml | 6.0.4 | MIT | <https://pypi.org/project/pyyaml/6.0.4/> |
| sqlalchemy | 2.1.10 | MIT | <https://pypi.org/project/sqlalchemy/2.1.10/> |
| sqlmodel | 0.0.50 | MIT | <https://pypi.org/project/sqlmodel/0.0.50/> |
| starlette | 1.10.0 | BSD-3-Clause | <https://pypi.org/project/starlette/1.10.0/> |
| typing-extensions | 4.16.0 | PSF-2.0 | <https://pypi.org/project/typing-extensions/4.16.0/> |
| typing-inspection | 0.4.5 | MIT | <https://pypi.org/project/typing-inspection/0.4.5/> |
| tzdata | 2026.6 | Apache-2.0 | <https://pypi.org/project/tzdata/2026.6/> |
| tzlocal | 5.4.5 | MIT | <https://pypi.org/project/tzlocal/5.4.5/> |
| uvicorn | 0.56.0 | BSD-3-Clause | <https://pypi.org/project/uvicorn/0.56.0/> |
| uvloop | 0.24.0 | MIT OR Apache-2.0 | <https://pypi.org/project/uvloop/0.24.0/> |
| watchfiles | 1.3.0 | MIT | <https://pypi.org/project/watchfiles/1.3.0/> |
| websockets | 17.4 | BSD-3-Clause | <https://pypi.org/project/websockets/17.4/> |

### Server (Python): pengembangan dan uji

| Paket | Versi | Lisensi | Sumber |
|---|---|---|---|
| anyio | 4.16.0 | MIT | <https://pypi.org/project/anyio/4.16.0/> |
| boolean-py | 5.0 | BSD-2-Clause | <https://pypi.org/project/boolean-py/5.0/> |
| cachecontrol | 0.15.0 | Apache-2.0 | <https://pypi.org/project/cachecontrol/0.15.0/> |
| certifi | 2026.11.20 | MPL-2.0 | <https://pypi.org/project/certifi/2026.11.20/> |
| charset-normalizer | 3.5.3 | MIT | <https://pypi.org/project/charset-normalizer/3.5.3/> |
| colorama | 0.4.6 | BSD-3-Clause | <https://pypi.org/project/colorama/0.4.6/> |
| cyclonedx-python-lib | 11.14.0 | Apache-2.0 | <https://pypi.org/project/cyclonedx-python-lib/11.14.0/> |
| defusedxml | 0.7.1 | PSF-2.0 | <https://pypi.org/project/defusedxml/0.7.1/> |
| filelock | 4.5.0 | MIT | <https://pypi.org/project/filelock/4.5.0/> |
| h11 | 0.16.0 | MIT | <https://pypi.org/project/h11/0.16.0/> |
| httpcore | 1.0.9 | BSD-3-Clause | <https://pypi.org/project/httpcore/1.0.9/> |
| httpx | 0.29.0 | BSD-3-Clause | <https://pypi.org/project/httpx/0.29.0/> |
| idna | 3.22 | BSD-3-Clause | <https://pypi.org/project/idna/3.22/> |
| iniconfig | 2.3.1 | MIT | <https://pypi.org/project/iniconfig/2.3.1/> |
| license-expression | 30.4.4 | Apache-2.0 | <https://pypi.org/project/license-expression/30.4.4/> |
| markdown-it-py | 4.3.0 | MIT | <https://pypi.org/project/markdown-it-py/4.3.0/> |
| mdurl | 0.1.2 | MIT | <https://pypi.org/project/mdurl/0.1.2/> |
| msgpack | 1.2.4 | Apache-2.0 | <https://pypi.org/project/msgpack/1.2.4/> |
| packageurl-python | 0.17.6 | MIT | <https://pypi.org/project/packageurl-python/0.17.6/> |
| packaging | 26.4 | Apache-2.0 OR BSD-2-Clause | <https://pypi.org/project/packaging/26.4/> |
| pip | 26.3.1 | MIT | <https://pypi.org/project/pip/26.3.1/> |
| pip-api | 0.0.35 | Apache-2.0 | <https://pypi.org/project/pip-api/0.0.35/> |
| pip-audit | 2.10.1 | Apache-2.0 | <https://pypi.org/project/pip-audit/2.10.1/> |
| pip-requirements-parser | 32.0.1 | MIT | <https://pypi.org/project/pip-requirements-parser/32.0.1/> |
| platformdirs | 4.14.10 | MIT | <https://pypi.org/project/platformdirs/4.14.10/> |
| pluggy | 1.7.0 | MIT | <https://pypi.org/project/pluggy/1.7.0/> |
| py-serializable | 2.2.0 | Apache-2.0 | <https://pypi.org/project/py-serializable/2.2.0/> |
| pygments | 2.21.0 | BSD-2-Clause | <https://pypi.org/project/pygments/2.21.0/> |
| pyparsing | 3.3.3 | MIT | <https://pypi.org/project/pyparsing/3.3.3/> |
| pytest | 9.2.0 | MIT | <https://pypi.org/project/pytest/9.2.0/> |
| pytest-asyncio | 1.5.0 | Apache-2.0 | <https://pypi.org/project/pytest-asyncio/1.5.0/> |
| requests | 2.34.2 | Apache-2.0 | <https://pypi.org/project/requests/2.34.2/> |
| respx | 0.23.1 | BSD-3-Clause | <https://pypi.org/project/respx/0.23.1/> |
| rich | 15.0.0 | MIT | <https://pypi.org/project/rich/15.0.0/> |
| sortedcontainers | 2.4.0 | Apache-2.0 | <https://pypi.org/project/sortedcontainers/2.4.0/> |
| tomli | 2.5.0 | MIT | <https://pypi.org/project/tomli/2.5.0/> |
| tomli-w | 1.2.0 | MIT | <https://pypi.org/project/tomli-w/1.2.0/> |
| typing-extensions | 4.16.0 | PSF-2.0 | <https://pypi.org/project/typing-extensions/4.16.0/> |
| urllib3 | 2.8.0 | MIT | <https://pypi.org/project/urllib3/2.8.0/> |

### Konsol (npm): masuk ke bundel aplikasi

| Paket | Versi | Lisensi | Sumber |
|---|---|---|---|
| @remix-run/route-pattern | 0.22.1 | MIT | <https://www.npmjs.com/package/@remix-run/route-pattern/v/0.22.1> |
| @tanstack/query-core | 5.108.7 | MIT | <https://www.npmjs.com/package/@tanstack/query-core/v/5.108.7> |
| @tanstack/react-query **(langsung)** | 5.108.7 | MIT | <https://www.npmjs.com/package/@tanstack/react-query/v/5.108.7> |
| @types/react **(langsung)** | 19.3.3 | MIT | <https://www.npmjs.com/package/@types/react/v/19.3.3> |
| @types/react-dom **(langsung)** | 19.3.0 | MIT | <https://www.npmjs.com/package/@types/react-dom/v/19.3.0> |
| cookie-es | 3.1.1 | MIT | <https://www.npmjs.com/package/cookie-es/v/3.1.1> |
| csstype | 3.2.4 | MIT | <https://www.npmjs.com/package/csstype/v/3.2.4> |
| react **(langsung)** | 19.3.1 | MIT | <https://www.npmjs.com/package/react/v/19.3.1> |
| react-dom **(langsung)** | 19.3.1 | MIT | <https://www.npmjs.com/package/react-dom/v/19.3.1> |
| react-router **(langsung)** | 8.5.4 | MIT | <https://www.npmjs.com/package/react-router/v/8.5.4> |
| scheduler | 0.28.0 | MIT | <https://www.npmjs.com/package/scheduler/v/0.28.0> |

### Konsol (npm): alat build dan pengembangan

| Paket | Versi | Lisensi | Sumber |
|---|---|---|---|
| @emnapi/core | 1.11.3 | MIT | <https://www.npmjs.com/package/@emnapi/core/v/1.11.3> |
| @emnapi/runtime | 1.11.3 | MIT | <https://www.npmjs.com/package/@emnapi/runtime/v/1.11.3> |
| @emnapi/wasi-threads | 1.2.3 | MIT | <https://www.npmjs.com/package/@emnapi/wasi-threads/v/1.2.3> |
| @jridgewell/gen-mapping | 0.3.13 | MIT | <https://www.npmjs.com/package/@jridgewell/gen-mapping/v/0.3.13> |
| @jridgewell/remapping | 2.3.5 | MIT | <https://www.npmjs.com/package/@jridgewell/remapping/v/2.3.5> |
| @jridgewell/resolve-uri | 3.1.3 | MIT | <https://www.npmjs.com/package/@jridgewell/resolve-uri/v/3.1.3> |
| @jridgewell/sourcemap-codec | 1.6.0 | MIT | <https://www.npmjs.com/package/@jridgewell/sourcemap-codec/v/1.6.0> |
| @jridgewell/trace-mapping | 0.3.31 | MIT | <https://www.npmjs.com/package/@jridgewell/trace-mapping/v/0.3.31> |
| @napi-rs/wasm-runtime | 1.2.2 | MIT | <https://www.npmjs.com/package/@napi-rs/wasm-runtime/v/1.2.2> |
| @oxc-project/types | 0.161.0 | MIT | <https://www.npmjs.com/package/@oxc-project/types/v/0.161.0> |
| @oxlint/binding-android-arm-eabi | 1.97.0 | MIT | <https://www.npmjs.com/package/@oxlint/binding-android-arm-eabi/v/1.97.0> |
| @oxlint/binding-android-arm64 | 1.97.0 | MIT | <https://www.npmjs.com/package/@oxlint/binding-android-arm64/v/1.97.0> |
| @oxlint/binding-darwin-arm64 | 1.97.0 | MIT | <https://www.npmjs.com/package/@oxlint/binding-darwin-arm64/v/1.97.0> |
| @oxlint/binding-darwin-x64 | 1.97.0 | MIT | <https://www.npmjs.com/package/@oxlint/binding-darwin-x64/v/1.97.0> |
| @oxlint/binding-freebsd-x64 | 1.97.0 | MIT | <https://www.npmjs.com/package/@oxlint/binding-freebsd-x64/v/1.97.0> |
| @oxlint/binding-linux-arm-gnueabihf | 1.97.0 | MIT | <https://www.npmjs.com/package/@oxlint/binding-linux-arm-gnueabihf/v/1.97.0> |
| @oxlint/binding-linux-arm-musleabihf | 1.97.0 | MIT | <https://www.npmjs.com/package/@oxlint/binding-linux-arm-musleabihf/v/1.97.0> |
| @oxlint/binding-linux-arm64-gnu | 1.97.0 | MIT | <https://www.npmjs.com/package/@oxlint/binding-linux-arm64-gnu/v/1.97.0> |
| @oxlint/binding-linux-arm64-musl | 1.97.0 | MIT | <https://www.npmjs.com/package/@oxlint/binding-linux-arm64-musl/v/1.97.0> |
| @oxlint/binding-linux-ppc64-gnu | 1.97.0 | MIT | <https://www.npmjs.com/package/@oxlint/binding-linux-ppc64-gnu/v/1.97.0> |
| @oxlint/binding-linux-riscv64-gnu | 1.97.0 | MIT | <https://www.npmjs.com/package/@oxlint/binding-linux-riscv64-gnu/v/1.97.0> |
| @oxlint/binding-linux-riscv64-musl | 1.97.0 | MIT | <https://www.npmjs.com/package/@oxlint/binding-linux-riscv64-musl/v/1.97.0> |
| @oxlint/binding-linux-s390x-gnu | 1.97.0 | MIT | <https://www.npmjs.com/package/@oxlint/binding-linux-s390x-gnu/v/1.97.0> |
| @oxlint/binding-linux-x64-gnu | 1.97.0 | MIT | <https://www.npmjs.com/package/@oxlint/binding-linux-x64-gnu/v/1.97.0> |
| @oxlint/binding-linux-x64-musl | 1.97.0 | MIT | <https://www.npmjs.com/package/@oxlint/binding-linux-x64-musl/v/1.97.0> |
| @oxlint/binding-openharmony-arm64 | 1.97.0 | MIT | <https://www.npmjs.com/package/@oxlint/binding-openharmony-arm64/v/1.97.0> |
| @oxlint/binding-win32-arm64-msvc | 1.97.0 | MIT | <https://www.npmjs.com/package/@oxlint/binding-win32-arm64-msvc/v/1.97.0> |
| @oxlint/binding-win32-ia32-msvc | 1.97.0 | MIT | <https://www.npmjs.com/package/@oxlint/binding-win32-ia32-msvc/v/1.97.0> |
| @oxlint/binding-win32-x64-msvc | 1.97.0 | MIT | <https://www.npmjs.com/package/@oxlint/binding-win32-x64-msvc/v/1.97.0> |
| @rolldown/binding-android-arm-eabi | 1.4.0 | MIT | <https://www.npmjs.com/package/@rolldown/binding-android-arm-eabi/v/1.4.0> |
| @rolldown/binding-android-arm64 | 1.4.0 | MIT | <https://www.npmjs.com/package/@rolldown/binding-android-arm64/v/1.4.0> |
| @rolldown/binding-darwin-arm64 | 1.4.0 | MIT | <https://www.npmjs.com/package/@rolldown/binding-darwin-arm64/v/1.4.0> |
| @rolldown/binding-darwin-x64 | 1.4.0 | MIT | <https://www.npmjs.com/package/@rolldown/binding-darwin-x64/v/1.4.0> |
| @rolldown/binding-freebsd-x64 | 1.4.0 | MIT | <https://www.npmjs.com/package/@rolldown/binding-freebsd-x64/v/1.4.0> |
| @rolldown/binding-linux-arm-gnueabihf | 1.4.0 | MIT | <https://www.npmjs.com/package/@rolldown/binding-linux-arm-gnueabihf/v/1.4.0> |
| @rolldown/binding-linux-arm64-gnu | 1.4.0 | MIT | <https://www.npmjs.com/package/@rolldown/binding-linux-arm64-gnu/v/1.4.0> |
| @rolldown/binding-linux-arm64-musl | 1.4.0 | MIT | <https://www.npmjs.com/package/@rolldown/binding-linux-arm64-musl/v/1.4.0> |
| @rolldown/binding-linux-ppc64-gnu | 1.4.0 | MIT | <https://www.npmjs.com/package/@rolldown/binding-linux-ppc64-gnu/v/1.4.0> |
| @rolldown/binding-linux-s390x-gnu | 1.4.0 | MIT | <https://www.npmjs.com/package/@rolldown/binding-linux-s390x-gnu/v/1.4.0> |
| @rolldown/binding-linux-x64-gnu | 1.4.0 | MIT | <https://www.npmjs.com/package/@rolldown/binding-linux-x64-gnu/v/1.4.0> |
| @rolldown/binding-linux-x64-musl | 1.4.0 | MIT | <https://www.npmjs.com/package/@rolldown/binding-linux-x64-musl/v/1.4.0> |
| @rolldown/binding-openharmony-arm64 | 1.4.0 | MIT | <https://www.npmjs.com/package/@rolldown/binding-openharmony-arm64/v/1.4.0> |
| @rolldown/binding-wasm32-wasi | 1.4.0 | MIT | <https://www.npmjs.com/package/@rolldown/binding-wasm32-wasi/v/1.4.0> |
| @rolldown/binding-win32-arm64-msvc | 1.4.0 | MIT | <https://www.npmjs.com/package/@rolldown/binding-win32-arm64-msvc/v/1.4.0> |
| @rolldown/binding-win32-x64-msvc | 1.4.0 | MIT | <https://www.npmjs.com/package/@rolldown/binding-win32-x64-msvc/v/1.4.0> |
| @rolldown/pluginutils | 1.1.2 | MIT | <https://www.npmjs.com/package/@rolldown/pluginutils/v/1.1.2> |
| @tailwindcss/node | 4.3.5 | MIT | <https://www.npmjs.com/package/@tailwindcss/node/v/4.3.5> |
| @tailwindcss/oxide | 4.3.5 | MIT | <https://www.npmjs.com/package/@tailwindcss/oxide/v/4.3.5> |
| @tailwindcss/oxide-android-arm64 | 4.3.5 | MIT | <https://www.npmjs.com/package/@tailwindcss/oxide-android-arm64/v/4.3.5> |
| @tailwindcss/oxide-darwin-arm64 | 4.3.5 | MIT | <https://www.npmjs.com/package/@tailwindcss/oxide-darwin-arm64/v/4.3.5> |
| @tailwindcss/oxide-darwin-x64 | 4.3.5 | MIT | <https://www.npmjs.com/package/@tailwindcss/oxide-darwin-x64/v/4.3.5> |
| @tailwindcss/oxide-freebsd-x64 | 4.3.5 | MIT | <https://www.npmjs.com/package/@tailwindcss/oxide-freebsd-x64/v/4.3.5> |
| @tailwindcss/oxide-linux-arm-gnueabihf | 4.3.5 | MIT | <https://www.npmjs.com/package/@tailwindcss/oxide-linux-arm-gnueabihf/v/4.3.5> |
| @tailwindcss/oxide-linux-arm64-gnu | 4.3.5 | MIT | <https://www.npmjs.com/package/@tailwindcss/oxide-linux-arm64-gnu/v/4.3.5> |
| @tailwindcss/oxide-linux-arm64-musl | 4.3.5 | MIT | <https://www.npmjs.com/package/@tailwindcss/oxide-linux-arm64-musl/v/4.3.5> |
| @tailwindcss/oxide-linux-x64-gnu | 4.3.5 | MIT | <https://www.npmjs.com/package/@tailwindcss/oxide-linux-x64-gnu/v/4.3.5> |
| @tailwindcss/oxide-linux-x64-musl | 4.3.5 | MIT | <https://www.npmjs.com/package/@tailwindcss/oxide-linux-x64-musl/v/4.3.5> |
| @tailwindcss/oxide-wasm32-wasi | 4.3.5 | MIT | <https://www.npmjs.com/package/@tailwindcss/oxide-wasm32-wasi/v/4.3.5> |
| @tailwindcss/oxide-win32-arm64-msvc | 4.3.5 | MIT | <https://www.npmjs.com/package/@tailwindcss/oxide-win32-arm64-msvc/v/4.3.5> |
| @tailwindcss/oxide-win32-x64-msvc | 4.3.5 | MIT | <https://www.npmjs.com/package/@tailwindcss/oxide-win32-x64-msvc/v/4.3.5> |
| @tailwindcss/vite **(langsung)** | 4.3.5 | MIT | <https://www.npmjs.com/package/@tailwindcss/vite/v/4.3.5> |
| @tybys/wasm-util | 0.10.3 | MIT | <https://www.npmjs.com/package/@tybys/wasm-util/v/0.10.3> |
| @types/node **(langsung)** | 26.6.12 | MIT | <https://www.npmjs.com/package/@types/node/v/26.6.12> |
| @typescript/typescript-aix-ppc64 | 7.0.2 | Apache-2.0 | <https://www.npmjs.com/package/@typescript/typescript-aix-ppc64/v/7.0.2> |
| @typescript/typescript-darwin-arm64 | 7.0.2 | Apache-2.0 | <https://www.npmjs.com/package/@typescript/typescript-darwin-arm64/v/7.0.2> |
| @typescript/typescript-darwin-x64 | 7.0.2 | Apache-2.0 | <https://www.npmjs.com/package/@typescript/typescript-darwin-x64/v/7.0.2> |
| @typescript/typescript-freebsd-arm64 | 7.0.2 | Apache-2.0 | <https://www.npmjs.com/package/@typescript/typescript-freebsd-arm64/v/7.0.2> |
| @typescript/typescript-freebsd-x64 | 7.0.2 | Apache-2.0 | <https://www.npmjs.com/package/@typescript/typescript-freebsd-x64/v/7.0.2> |
| @typescript/typescript-linux-arm | 7.0.2 | Apache-2.0 | <https://www.npmjs.com/package/@typescript/typescript-linux-arm/v/7.0.2> |
| @typescript/typescript-linux-arm64 | 7.0.2 | Apache-2.0 | <https://www.npmjs.com/package/@typescript/typescript-linux-arm64/v/7.0.2> |
| @typescript/typescript-linux-loong64 | 7.0.2 | Apache-2.0 | <https://www.npmjs.com/package/@typescript/typescript-linux-loong64/v/7.0.2> |
| @typescript/typescript-linux-mips64el | 7.0.2 | Apache-2.0 | <https://www.npmjs.com/package/@typescript/typescript-linux-mips64el/v/7.0.2> |
| @typescript/typescript-linux-ppc64 | 7.0.2 | Apache-2.0 | <https://www.npmjs.com/package/@typescript/typescript-linux-ppc64/v/7.0.2> |
| @typescript/typescript-linux-riscv64 | 7.0.2 | Apache-2.0 | <https://www.npmjs.com/package/@typescript/typescript-linux-riscv64/v/7.0.2> |
| @typescript/typescript-linux-s390x | 7.0.2 | Apache-2.0 | <https://www.npmjs.com/package/@typescript/typescript-linux-s390x/v/7.0.2> |
| @typescript/typescript-linux-x64 | 7.0.2 | Apache-2.0 | <https://www.npmjs.com/package/@typescript/typescript-linux-x64/v/7.0.2> |
| @typescript/typescript-netbsd-arm64 | 7.0.2 | Apache-2.0 | <https://www.npmjs.com/package/@typescript/typescript-netbsd-arm64/v/7.0.2> |
| @typescript/typescript-netbsd-x64 | 7.0.2 | Apache-2.0 | <https://www.npmjs.com/package/@typescript/typescript-netbsd-x64/v/7.0.2> |
| @typescript/typescript-openbsd-arm64 | 7.0.2 | Apache-2.0 | <https://www.npmjs.com/package/@typescript/typescript-openbsd-arm64/v/7.0.2> |
| @typescript/typescript-openbsd-x64 | 7.0.2 | Apache-2.0 | <https://www.npmjs.com/package/@typescript/typescript-openbsd-x64/v/7.0.2> |
| @typescript/typescript-sunos-x64 | 7.0.2 | Apache-2.0 | <https://www.npmjs.com/package/@typescript/typescript-sunos-x64/v/7.0.2> |
| @typescript/typescript-win32-arm64 | 7.0.2 | Apache-2.0 | <https://www.npmjs.com/package/@typescript/typescript-win32-arm64/v/7.0.2> |
| @typescript/typescript-win32-x64 | 7.0.2 | Apache-2.0 | <https://www.npmjs.com/package/@typescript/typescript-win32-x64/v/7.0.2> |
| @vitejs/plugin-react **(langsung)** | 6.3.1 | MIT | <https://www.npmjs.com/package/@vitejs/plugin-react/v/6.3.1> |
| detect-libc | 2.1.2 | Apache-2.0 | <https://www.npmjs.com/package/detect-libc/v/2.1.2> |
| enhanced-resolve | 5.27.2 | MIT | <https://www.npmjs.com/package/enhanced-resolve/v/5.27.2> |
| fdir | 6.5.0 | MIT | <https://www.npmjs.com/package/fdir/v/6.5.0> |
| fsevents | 2.3.3 | MIT | <https://www.npmjs.com/package/fsevents/v/2.3.3> |
| graceful-fs | 4.2.12 | BlueOak-1.0.0 | <https://www.npmjs.com/package/graceful-fs/v/4.2.12> |
| jiti | 2.7.0 | MIT | <https://www.npmjs.com/package/jiti/v/2.7.0> |
| lightningcss | 1.33.0 | MPL-2.0 | <https://www.npmjs.com/package/lightningcss/v/1.33.0> |
| lightningcss-android-arm64 | 1.33.0 | MPL-2.0 | <https://www.npmjs.com/package/lightningcss-android-arm64/v/1.33.0> |
| lightningcss-darwin-arm64 | 1.33.0 | MPL-2.0 | <https://www.npmjs.com/package/lightningcss-darwin-arm64/v/1.33.0> |
| lightningcss-darwin-x64 | 1.33.0 | MPL-2.0 | <https://www.npmjs.com/package/lightningcss-darwin-x64/v/1.33.0> |
| lightningcss-freebsd-x64 | 1.33.0 | MPL-2.0 | <https://www.npmjs.com/package/lightningcss-freebsd-x64/v/1.33.0> |
| lightningcss-linux-arm-gnueabihf | 1.33.0 | MPL-2.0 | <https://www.npmjs.com/package/lightningcss-linux-arm-gnueabihf/v/1.33.0> |
| lightningcss-linux-arm64-gnu | 1.33.0 | MPL-2.0 | <https://www.npmjs.com/package/lightningcss-linux-arm64-gnu/v/1.33.0> |
| lightningcss-linux-arm64-musl | 1.33.0 | MPL-2.0 | <https://www.npmjs.com/package/lightningcss-linux-arm64-musl/v/1.33.0> |
| lightningcss-linux-x64-gnu | 1.33.0 | MPL-2.0 | <https://www.npmjs.com/package/lightningcss-linux-x64-gnu/v/1.33.0> |
| lightningcss-linux-x64-musl | 1.33.0 | MPL-2.0 | <https://www.npmjs.com/package/lightningcss-linux-x64-musl/v/1.33.0> |
| lightningcss-win32-arm64-msvc | 1.33.0 | MPL-2.0 | <https://www.npmjs.com/package/lightningcss-win32-arm64-msvc/v/1.33.0> |
| lightningcss-win32-x64-msvc | 1.33.0 | MPL-2.0 | <https://www.npmjs.com/package/lightningcss-win32-x64-msvc/v/1.33.0> |
| magic-string | 1.4.5 | MIT | <https://www.npmjs.com/package/magic-string/v/1.4.5> |
| nanoid | 3.3.20 | MIT | <https://www.npmjs.com/package/nanoid/v/3.3.20> |
| napi-windows-process-start-time | 0.1.0 | MIT | <https://www.npmjs.com/package/napi-windows-process-start-time/v/0.1.0> |
| oxlint **(langsung)** | 1.97.0 | MIT | <https://www.npmjs.com/package/oxlint/v/1.97.0> |
| picocolors | 1.1.1 | ISC | <https://www.npmjs.com/package/picocolors/v/1.1.1> |
| picomatch | 4.0.7 | MIT | <https://www.npmjs.com/package/picomatch/v/4.0.7> |
| postcss | 8.5.35 | MIT | <https://www.npmjs.com/package/postcss/v/8.5.35> |
| rolldown | 1.4.0 | MIT | <https://www.npmjs.com/package/rolldown/v/1.4.0> |
| source-map-js | 1.3.0 | BSD-3-Clause | <https://www.npmjs.com/package/source-map-js/v/1.3.0> |
| tailwindcss **(langsung)** | 4.3.5 | MIT | <https://www.npmjs.com/package/tailwindcss/v/4.3.5> |
| tapable | 2.3.6 | MIT | <https://www.npmjs.com/package/tapable/v/2.3.6> |
| tinyglobby | 0.2.17 | MIT | <https://www.npmjs.com/package/tinyglobby/v/0.2.17> |
| tslib | 2.8.1 | 0BSD | <https://www.npmjs.com/package/tslib/v/2.8.1> |
| typescript **(langsung)** | 7.0.2 | Apache-2.0 | <https://www.npmjs.com/package/typescript/v/7.0.2> |
| undici-types | 8.9.0 | MIT | <https://www.npmjs.com/package/undici-types/v/8.9.0> |
| vite **(langsung)** | 8.4.2 | MIT | <https://www.npmjs.com/package/vite/v/8.4.2> |

