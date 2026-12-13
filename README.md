# Relay Peringatan

**Asisten relay peringatan geologi untuk operator Pusdalops BPBD.**
Karya tim **Scott Pilgrim vs. My GPA** untuk MAGMA API Hackathon 2026.

- Aplikasi daring: <https://magmaapihack-production.up.railway.app/> (pilih "Masuk sebagai Operator" atau "Masuk sebagai Koordinator")
- Video demonstrasi dan dokumentasi: <https://drive.google.com/drive/folders/1-FPavUYhnquD8IESOpJXd2FQ1L1mg8yd?usp=sharing>
- Kode sumber: <https://github.com/fadhilr2/magma_api_hack>

> Data: **MAGMA Indonesia, PVMBG**. Relay Peringatan **bukan kanal peringatan resmi PVMBG**. Aplikasi ini hanya menyiapkan draf dari data PVMBG untuk disetujui manusia di BPBD; aplikasi tidak menerbitkan, mengubah, atau memprakirakan status gunung api.

![Halaman draf Relay Peringatan: rekomendasi PVMBG apa adanya, tombol ajukan untuk persetujuan, dan desa penerima beserta zona KRB-nya](docs/img/draf.png)

## Daftar isi

1. [Masalah](#1-masalah)
2. [Solusi dan cara kerja](#2-solusi-dan-cara-kerja)
3. [Fitur utama](#3-fitur-utama)
4. [Pemanfaatan API MAGMA](#4-pemanfaatan-api-magma)
5. [Mengikuti format resmi](#5-mengikuti-format-resmi)
6. [Teknologi](#6-teknologi)
7. [Instalasi dan menjalankan](#7-instalasi-dan-menjalankan)
8. [Penggunaan singkat](#8-penggunaan-singkat)
9. [Keamanan](#9-keamanan)
10. [Akurasi dan atribusi](#10-akurasi-dan-atribusi)
11. [Komponen dan lisensi](#11-komponen-dan-lisensi)
12. [Penggunaan asisten AI](#12-penggunaan-asisten-ai)
13. [Keberlanjutan dan pengembangan lanjut](#13-keberlanjutan-dan-pengembangan-lanjut)
14. [Referensi](#14-referensi)
15. [Hak cipta](#15-hak-cipta)

## 1. Masalah

PVMBG menerbitkan tingkat aktivitas dan rekomendasi gunung api melalui MAGMA. Warga yang harus bertindak menerimanya lewat **relay manual**: operator Pusdalops BPBD menerima, memeriksa, menyusun, meminta persetujuan, lalu mengirim ke setiap kanal dan setiap desa satu per satu (BPBD Provinsi Bali, 2023, §3.6–3.7). Di rantai inilah peringatan bisa terlambat, berubah, atau hilang:

- **Tidak sampai.** "Masyarakat tidak selalu menerima peringatan dini yang dikeluarkan oleh lembaga terkait" (BNPB, 2012, §2.1). Pada 1 Februari 2014 di Sinabung, 16 pengunjung memasuki zona larangan 5 km di Sukameriah dan meninggal karena awan panas (Andreastuti dkk., 2023).
- **Berubah di tengah jalan.** Di Raung (2015), BPBD setempat menyiapkan zona evakuasi 20 km dari sumber tidak resmi, padahal PVMBG merekomendasikan 3 km. Di Agung (2017), misinformasi memicu pengungsian yang tidak perlu (Andreastuti dkk., 2023).
- **Lambat.** Pelajaran dari tsunami Palu 2018 menyoroti pentingnya "rantai administrasi sistem peringatan dini yang ringkas dan jelas untuk mempercepat proses pengambilan keputusan aktivasi peringatan dini sehingga Golden Time yang tersisa dapat termanfaatkan dengan baik" (BPBD Provinsi Bali, 2023, §5.2, hlm. 52).
- **Tidak ada bukti terima.** Panduan meminta pelapor mengonfirmasi bahwa laporan telah diterima (BPBD Provinsi Bali, 2023, §3.7.7), tetapi alat yang tersedia hanya grup WhatsApp: tanpa format baku, tanpa jejak persetujuan, dan tanpa tahu siapa yang sudah menerima.

Warga sudah punya aplikasi MAGMA. **Langkah relay di BPBD-lah yang belum punya alat.**

## 2. Solusi dan cara kerja

Relay Peringatan mengerjakan empat hal:

| Deteksi | Susun | Setujui | Konfirmasi |
|---|---|---|---|
| Pemantau otomatis membaca perubahan level, laporan erupsi (VEN), gerakan tanah, dan gempa bumi dari MAGMA | Draf dalam format resmi BPBD, dengan zona bahaya (KRB) dan imbauan per desa | Oleh manusia: operator mengajukan, koordinator menyetujui | Setiap desa mendapat tautan dan menekan "Diterima"; operator melihat siapa yang belum |

```
API MAGMA ──► Server Relay Peringatan ──► Draf ──► Persetujuan ──► Kanal & desa
 (sumber       token di server, cache,      format    operator →      WhatsApp, media sosial,
  kebenaran)   batas < 60 permintaan/menit, BPBD      koordinator     pengeras suara, cetak A4,
               pemantau berkala                                       tautan "Diterima" per desa
```

Data gunung api adalah **peringatan dini**. Data gerakan tanah dan gempa bumi adalah kajian PVMBG setelah kejadian, jadi keduanya diproses sebagai **imbauan tindak lanjut** lewat alur yang sama. Peringatan tsunami adalah wewenang BMKG; draf hanya menampilkan penanda potensi tsunami dari PVMBG dan merujuk ke BMKG.

## 3. Fitur utama

- **Pemantau otomatis**: memeriksa gunung api yang dipantau secara berkala dan langsung membuat draf saat level berubah atau ada laporan erupsi.
- **Draf format BPBD**: judul, waktu, level dan rekomendasi PVMBG apa adanya (dikunci, tidak bisa diubah), sumber, *disclaimer*, kontak Pusdalops, penjelasan istilah, dan jadwal pembaruan berikutnya.
- **Zona bahaya per desa**: setiap desa dicek ke KRB gunung api, gerakan tanah, gempa bumi, dan tsunami berdasarkan koordinatnya, lalu diberi imbauan sesuai zonanya.
- **Tugas per level**: daftar tugas Pusdalops sesuai level aktivitas.
- **Periksa silang**: laporan MAGMA, siaran pers PVMBG, kamera (CCTV), dan seismogram bila tersedia, ditampilkan di samping draf sebelum diajukan.
- **Persetujuan dua orang**: operator mengajukan, koordinator menyetujui atau mengembalikan dengan catatan. Teks dibekukan pada versi yang disetujui, dan setiap langkah tercatat.
- **Empat keluaran dari satu draf**: pesan WhatsApp per desa, takarir media sosial, naskah pengeras suara (teks standar BNPB 2012), dan lembar cetak A4.
- **Konfirmasi desa**: satu tautan per desa, dibuka di ponsel tanpa instalasi dan tanpa akun, dengan tombol "Diterima". Panel penerimaan menunjukkan desa yang belum konfirmasi dan lini waktu relay.
- **Simulasi**: memutar ulang kejadian MAGMA yang sudah lewat untuk latihan atau demo. Hasilnya draf berlabel SIMULASI yang tidak pernah terkirim otomatis.
- **Wilayah dan desa**: memilih provinsi, kabupaten, dan gunung api yang dipantau dari daftar MAGMA, lalu menambahkan desa beserta titik koordinatnya.
- **Kesehatan sistem**: status koneksi MAGMA, kuota harian, keadaan pemantau, dan log panggilan API.

## 4. Pemanfaatan API MAGMA

Aplikasi memakai **19 endpoint resmi** dari dokumentasi API MAGMA. Semua panggilan berjalan di server; peramban tidak pernah memegang token.

| Kelompok | Endpoint | Dipakai untuk | Modul |
|---|---|---|---|
| Akses | `login/stakeholder` | Mengambil token dengan App ID dan Secret Key; token disimpan terenkripsi dan dipakai ulang | `app/magma/token_store.py` |
| Deteksi | `volcano/list` | Daftar gunung api dan level terkini | `app/hazards/volcano.py`, `app/localise/area.py` |
| | `volcano/ven/filter` | Laporan erupsi baru | `app/hazards/volcano.py` |
| | `home/esdm` | Ringkasan kejadian terbaru (sorotan) | `app/watcher/jobs.py` |
| | `ground-movement/filter` | Tanggapan gerakan tanah baru | `app/hazards/ground_movement.py` |
| | `earthquake-tsunami/filter` | Kajian gempa bumi baru | `app/hazards/earthquake.py` |
| Isi draf | `volcano/var/{code}` | Laporan aktivitas (VAR): level dan rekomendasi PVMBG | `app/hazards/volcano.py` |
| | `volcano/ven/{id}` | Rincian laporan erupsi | `app/hazards/volcano.py` |
| | `ground-movement/{id}` | Rincian dan rekomendasi gerakan tanah | `app/hazards/ground_movement.py` |
| | `earthquake-tsunami/{id}` | Rincian dan rekomendasi gempa bumi | `app/hazards/earthquake.py` |
| Zona desa | `public/geohazard/my-location` | KRB gunung api, gerakan tanah, gempa bumi, dan tsunami pada titik desa | `app/localise/service.py` |
| Verifikasi | `volcano/visual` | Kamera (CCTV) gunung api | `app/drafting/verification.py` |
| | `volcano/helicorder` | Seismogram | `app/drafting/verification.py` |
| | `press-release` | Siaran pers PVMBG | `app/drafting/verification.py` |
| Wilayah | `area/provinces` | Daftar provinsi | `app/localise/area.py` |
| | `area/provinces/{id}/cities` | Daftar kabupaten/kota | `app/localise/area.py` |
| | `area/cities/{id}/districts` | Daftar kecamatan | `app/localise/area.py` |
| Simulasi | `volcano/list/status-date` | Riwayat perubahan level untuk diputar ulang | `app/simulation/service.py` |
| | `volcano/var/filter` | Laporan aktivitas lampau | `app/hazards/volcano.py` |

**Cara aplikasi menjaga API MAGMA** (`app/magma/`):

- **Batas permintaan**: paling banyak 50 permintaan per menit (di bawah batas 60), batas lunak 4.000 per hari (pemantau melambat), dan batas keras 4.800 per hari. Permintaan yang dimulai operator tetap dilayani setelah batas keras.
- **Cache**: setiap jawaban disimpan dengan waktu kedaluwarsa. Jika MAGMA tidak bisa dihubungi, data lama ditampilkan dengan **penanda kedaluwarsa**, tidak pernah sebagai data terkini.
- **Satu login**: token disimpan terenkripsi (Fernet) dan dipakai ulang sampai masa berlakunya habis, sehingga tidak ada login berulang.
- **Log panggilan**: setiap panggilan (alamat, status, durasi) terlihat di halaman Sistem.

Rincian setiap endpoint: [backend/docs/api/magma-api.md](backend/docs/api/magma-api.md).

## 5. Mengikuti format resmi

Relay Peringatan tidak membuat format baru. Draf dan keluarannya mengikuti dokumen yang sudah dipakai BPBD:

- **Draf** memuat enam unsur Laporan Bencana Tingkat Awal: judul, keterangan waktu, isi, sumber informasi, *disclaimer*, dan kontak Pusdalops (BPBD Provinsi Bali, 2023, §3.8.1).
- **Naskah pengeras suara** mengikuti teks standar BNPB, "Disini … berdasarkan kondisi … ditetapkan pada status … Untuk masyarakat di sekitar … dihimbau untuk …" (BNPB, 2012, hlm. 20).
- **Imbauan per zona** diterjemahkan dari tabel level dan KRB dalam Andreastuti dkk. (2023), dengan sumbernya dicantumkan di draf.

| Teks standar BNPB (2012) | Naskah pengeras suara Relay Peringatan |
|---|---|
| ![Teks standar pengeras suara BNPB 2012](docs/img/sop-bnpb.png) | ![Naskah pengeras suara untuk Desa Dukun](docs/img/pengeras-suara.png) |

## 6. Teknologi

| Bagian | Teknologi |
|---|---|
| Server | Python 3.12, FastAPI, Uvicorn, HTTPX, APScheduler (pemantau), SQLModel/SQLAlchemy dengan SQLite |
| Keamanan | argon2-cffi (kata sandi), cryptography/Fernet (token MAGMA), nh3 (sanitasi HTML) |
| Konsol operator | React 19, TypeScript, React Router, TanStack Query, Tailwind CSS, Vite |
| Uji | pytest, pytest-asyncio, respx (254 uji) |
| Penerapan | Docker (satu image: konsol + server), Railway dengan HTTPS dan volume untuk database |
| Data pendukung | API MAGMA (utama); emsifa/api-wilayah-indonesia untuk daftar desa dan titik tengahnya, karena MAGMA tidak menyediakan daftar desa |

## 7. Instalasi dan menjalankan

### Prasyarat

- Python 3.12 dan [uv](https://docs.astral.sh/uv/)
- Node.js 24 atau lebih baru dan npm
- App ID dan Secret Key API MAGMA dari PVMBG

### Konfigurasi

```sh
cd backend
cp .env.example .env
```

Isi `.env`:

| Variabel | Isi |
|---|---|
| `MAGMA_APP_ID`, `MAGMA_SECRET_KEY` | Kredensial dari PVMBG |
| `APP_SECRET` | String acak panjang: `python -c "import secrets; print(secrets.token_urlsafe(48))"` |
| `SEED_OPERATOR_PASSWORD`, `SEED_COORDINATOR_PASSWORD` | Kata sandi akun operator dan koordinator (dibuat saat server pertama kali jalan) |
| `PUBLIC_BASE_URL` | Alamat publik aplikasi, untuk tautan desa |
| `WATCH_VOLCANO_CODES` | Kode gunung api yang dipantau, misalnya `MER`, sampai wilayah disimpan dari konsol |

`.env` tidak pernah masuk repositori.

### Menjalankan untuk pengembangan

```sh
# Terminal 1: server, http://localhost:8000
cd backend
uv sync
uv run uvicorn app.main:app --reload

# Terminal 2: konsol, http://localhost:5173
cd frontend
npm ci
npm run dev
```

Untuk satu alamat saja, jalankan `npm run build` di `frontend`; server lalu menyajikan konsol di <http://localhost:8000>.

### Docker

```sh
docker build -t relay-peringatan .
docker run -p 8000:8000 --env-file backend/.env -e DATABASE_PATH=/data/app.db -v relay-data:/data relay-peringatan
```

Database SQLite dan token MAGMA tersimpan di volume `/data`. Railway membaca `railway.toml` dan `Dockerfile` yang sama.

### Uji

```sh
cd backend && uv run pytest
cd frontend && npm run typecheck && npm run lint
```

## 8. Penggunaan singkat

1. **Masuk** sebagai Operator. Di aplikasi daring, login demo tanpa kata sandi sengaja dibuka untuk penilaian.
2. **Wilayah**: pilih provinsi, kabupaten, dan gunung api yang dipantau, lalu isi kontak Pusdalops.
3. **Desa**: tambahkan desa beserta titiknya; zona bahaya diambil otomatis dari MAGMA.
4. **Kotak masuk**: draf muncul sendiri saat MAGMA menerbitkan kejadian. Untuk mencoba, buka **Simulasi**, pilih gunung api, lalu "Putar ulang".
5. **Draf**: periksa silang di tab Verifikasi, isi catatan, lalu **Ajukan**. Ganti ke Koordinator untuk **Setujui**.
6. **Keluaran**: salin pesan per kanal, lalu **Kirim**. Setiap desa mendapat tautan "Diterima"; tab **Penerimaan** menunjukkan siapa yang belum.

## 9. Keamanan

- **Rahasia di server**: App ID, Secret Key, dan token hanya ada di variabel lingkungan atau tersimpan terenkripsi di database server. Tidak ada rahasia di kode sumber, riwayat git, atau kode sisi klien. Contoh konfigurasi: [backend/.env.example](backend/.env.example).
- **HTTPS**: aplikasi daring berjalan di HTTPS Railway, dengan header HSTS, `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, dan `Referrer-Policy`.
- **Autentikasi**: semua API kecuali login dan halaman desa memerlukan sesi. Kata sandi di-*hash* dengan Argon2, dan lima kali salah mengunci akun selama 15 menit. Peran dipisah: hanya koordinator yang bisa menyetujui. Tidak ada fungsi administrasi tanpa login.
- **Validasi masukan**: semua masukan divalidasi Pydantic dengan batas panjang. HTML disanitasi dengan nh3. Permintaan yang mengubah data wajib membawa header `X-Requested-With` (perlindungan CSRF), dan konflik versi ditolak (409).
- **Tanpa unggah berkas**: aplikasi tidak menerima unggahan berkas.
- **Tautan desa**: kode acak per desa, dengan batas laju untuk konfirmasi dan `Referrer-Policy: no-referrer`.

**Pemindaian kerentanan dependensi** (13 Desember 2026):

| Alat | Cakupan | Hasil |
|---|---|---|
| `pip-audit` 2.10.1 | Semua paket Python (produksi dan pengembangan) | Tidak ada kerentanan yang diketahui |
| `npm audit` (npm 11.4.0) | Semua paket konsol | 0 kerentanan |

Keluaran lengkap: [docs/SECURITY-SCAN.md](docs/SECURITY-SCAN.md).

## 10. Akurasi dan atribusi

- Setiap tampilan informasi kebencanaan mencantumkan **"MAGMA Indonesia, PVMBG"**, waktu terbit atau pembaruan terakhir, dan keterangan bahwa aplikasi **bukan kanal peringatan resmi PVMBG**.
- Level dan rekomendasi disalin **apa adanya** dari MAGMA dan dikunci di draf. Aplikasi tidak menafsirkan ulang atau memprakirakan status.
- Data dari cache selalu disertai waktu pembaruannya dan ditandai jika sudah kedaluwarsa.
- Aplikasi tidak memakai logo PVMBG, Badan Geologi, Kementerian ESDM, maupun BNPB.

## 11. Komponen dan lisensi

Semua komponen berlisensi *open source* (MIT, BSD, Apache-2.0, MPL-2.0, PSF, ISC, 0BSD, BlueOak). Komponen utama:

| Komponen | Versi | Lisensi |
|---|---|---|
| FastAPI | 0.167.0 | MIT |
| Uvicorn | 0.56.0 | BSD-3-Clause |
| HTTPX | 0.29.0 | BSD-3-Clause |
| APScheduler | 3.11.3 | MIT |
| SQLModel | 0.0.50 | MIT |
| cryptography | 51.0.1 | Apache-2.0 OR BSD-3-Clause |
| React | 19.3.1 | MIT |
| Vite | 8.4.2 | MIT |
| Tailwind CSS | 4.3.5 | MIT |
| TypeScript | 7.0.2 | Apache-2.0 |

Daftar lengkap dengan versi, sumber, dan lisensi setiap paket, beserta layanan eksternal: [docs/DEPENDENCIES.md](docs/DEPENDENCIES.md).

Teks lisensi pustaka yang ikut di dalam konsol dihasilkan otomatis saat `npm run build` dan disajikan aplikasi di [/third-party-licenses.txt](https://magmaapihack-production.up.railway.app/third-party-licenses.txt). Paket Python membawa berkas lisensinya sendiri di dalam image Docker.

## 12. Penggunaan asisten AI

| Asisten | Kegunaan |
|---|---|
| Claude Code (Anthropic) | Membantu riset dokumen rujukan, perancangan arsitektur, penulisan dan pengujian kode server dan konsol, penerapan di Railway, video demo, serta dokumentasi |

Tim meninjau dan bertanggung jawab atas seluruh kode, termasuk bagian yang dihasilkan dengan bantuan AI.

## 13. Keberlanjutan dan pengembangan lanjut

- **Mudah diambil alih**: satu image Docker, satu database SQLite, dan konfigurasi lewat variabel lingkungan. Biaya jalan rendah, dan semua komponen *open source*.
- **Hemat kuota MAGMA**: cache, batas harian, dan pemantau yang melambat menjaga satu instans tetap di bawah kuota.
- **Untuk setiap BPBD**: wilayah, gunung api, dan desa diatur dari konsol, tanpa mengubah kode.
- **Pengembangan lanjut**: kirim langsung lewat WhatsApp Business API atau SMS gateway, banyak BPBD dalam satu instans, uji lapangan bersama operator Pusdalops, dan PostgreSQL untuk skala lebih besar.
- **Batasan saat ini**: pengiriman masih disalin manual ke tiap kanal; satu instans melayani satu BPBD; konfirmasi desa bergantung pada jaringan seluler.

## 14. Referensi

- Andreastuti, S. D., Paripurno, E. T., Subandriyo, S., Syahbana, D. K., & Prayoga, A. S. (2023). Volcano disaster risk management during crisis: implementation of risk communication in Indonesia. *Journal of Applied Volcanology*, 12, 3. <https://doi.org/10.1186/s13617-023-00129-2>
- BNPB. (2012, September). *Pedoman Sistem Peringatan Dini Berbasis Masyarakat.* Badan Nasional Penanggulangan Bencana.
- BPBD Provinsi Bali. (2023, Desember). *Buku Panduan Personil UPTD Pengendalian Bencana Daerah BPBD Provinsi Bali*, Edisi Kedua.
- Lessy, M. R., Lassa, J., & Zander, K. K. (2024). Understanding multi-hazard interactions and impacts on small-island communities: Insights from the active volcano island of Ternate, Indonesia. *Sustainability*, 16, 6894. <https://doi.org/10.3390/su16166894>
- PVMBG. Dokumentasi API MAGMA Indonesia (diberikan kepada peserta MAGMA API Hackathon 2026).

## 15. Hak cipta

Repositori ini sengaja tidak memakai lisensi *open source*. Sesuai Peraturan dan Ketentuan MAGMA API Hackathon 2026 §9, hak ekonomi atas program, aplikasi, kode sumber, dokumentasi, desain, dan hasil karya lain dalam repositori ini dialihkan kepada **PVMBG, Badan Geologi, Kementerian ESDM**, termasuk untuk penggunaan, pengembangan, penggandaan, pengubahan, pemeliharaan, integrasi, dan distribusinya. Hak moral tetap melekat pada tim Scott Pilgrim vs. My GPA sebagai pencipta.

Komponen pihak ketiga tetap tunduk pada lisensi masing-masing; daftarnya ada di [docs/DEPENDENCIES.md](docs/DEPENDENCIES.md).
