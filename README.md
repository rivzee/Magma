# VolcaAlert

**Portal Saluran Siaga, Poster Peta Bahaya, & Artikel Mitigasi Gunung Api Indonesia (Open Source)**  
*Karya Peserta MAGMA API Hackathon 2026 | Tema: Geological Disaster Resilience*

- **Demo Live (HTTPS):** https://volca-alert.vercel.app/
- **Repositori Open Source:** https://github.com/rivzee/VolcaAlert

> **Atribusi Sumber & Disclaimer (Pasal 8.1 & 8.5):**  
> Sumber data kebencanaan pada aplikasi ini merujuk pada **MAGMA Indonesia, PVMBG** (Pusat Vulkanologi dan Mitigasi Bencana Geologi, Badan Geologi, Kementerian ESDM — https://magma.esdm.go.id). **Aplikasi ini bersifat independen, bukan merupakan kanal peringatan resmi PVMBG**, tidak mengubah tingkat aktivitas gunung api resmi, dan **tidak memprediksi jam letusan**.

---

## 1. Ringkasan Proyek & Masalah yang Diselesaikan

1. **Bahasa Teknis PVMBG ke Panduan Awam Siap Tindak:** Data teknis pemantauan gunung api (tingkat aktivitas, kegempaan vulkanik dalam, amplitudo tremor, kode VONA, radius sektoral) dikonversi otomatis menjadi **poster peta area bahaya PNG**, **ringkasan Saluran WhatsApp 1-arah**, **artikel mitigasi terstruktur**, dan **FAQ praktis warga**.
2. **Arsitektur Deterministik Tanpa AI (0% Risiko Halusinasi):** Seluruh konversi teks mitigasi, perhitungan jarak desa (*Haversine*), dan validasi integritas `4/4` parameter berjalan 100% deterministik berbasis aturan SOP baku PVMBG/BNPB (`< 10 ms`, tanpa ketergantungan API AI berbayar).
3. **Cakupan Nasional 68 Gunung Api Aktif Tipe A:** Dilengkapi peta interaktif dengan pemilih lapisan (**Peta Jalan OSM**, **Topografi Gunung**, **Citra Satelit**), direktori 68 gunung api aktif Indonesia, serta riwayat pembaruan lintas wilayah.

---

## 2. Fitur Utama yang Berjalan di Aplikasi

### Tab 1: Saluran & Artikel Siaga (Tata Letak Full-Width + 3 Sub-Tab)
- **Hero Peta & Status Lebar Penuh:**
  - Peta interaktif Leaflet dengan **Layer Switcher** (*OpenStreetMap*, *OpenTopoMap*, *Esri World Imagery*), cincin zona bahaya 4-level BPPTKG, sektor bahaya dinamis, dan tombol aksi (**Unduh Poster PNG**, **Simpan Offline**, **Teruskan ke WA**).
  - Baris **Ringkasan Buletin** 1-kalimat siap salin + **Banner Status 3 Blok** (*Arahan Utama PVMBG*, *Tingkat Aktivitas & Radius*, *Status & Telemetri Terkini*).
  - Default tampilan mengarah ke **G. Tangkuban Parahu (Bandung Barat & Subang, Jawa Barat)** dengan zona waktu default **WIB (`UTC+7`)** dan pembaruan otomatis berkala (`60 detik`).
- **Sub-Tab 1 — Info Dampak & Saluran WA:**
  - Pratinjau **Saluran WhatsApp 1-Arah** lengkap dengan poster peta PNG otomatis (`/api/poster.png`), tombol *Teruskan ke WhatsApp*, dan pratinjau **SMS 2G GSM-7 (<= 160 karakter)** untuk pengembangan wilayah minim internet.
  - 6 kartu metrik Pos PGA, tabel **Daftar Desa Terdampak & Jarak Pasti dari Kawah**, panduan tindakan per zona (Merah/Kuning/Hijau), dan info posko pengungsian.
- **Sub-Tab 2 — Artikel Mitigasi & FAQ Warga:**
  - Ringkasan kondisi & arti status level, 3 jenis ancaman spesifik (primer, sekunder/lahar hujan, hujan abu & gas), perlindungan kesehatan/air/atap, checklist tas siaga, serta **4 Tanya Jawab Praktis Warga (FAQ)**.
- **Sub-Tab 3 — Riwayat & Gunung Sekitar:**
  - Kronologi rilis aktivitas gunung terpilih berdampingan dengan daftar cepat gunung api aktif lain di wilayah yang sama.

### Tab 2: Direktori & Riwayat Nusantara (68 Gunung)
- 4 kartu ringkasan status interaktif (*Total 68 Gunung*, *Level III Siaga*, *Level II Waspada*, *Level I Normal*).
- Peta sebaran 68 gunung api aktif Tipe A Indonesia (klik titik langsung membuka detail gunung), filter nama/provinsi/wilayah/status, serta linimasa riwayat nasional.

### Tab 3: Alur Data API MAGMA & Penerbitan
- Inspektor payload JSON API MAGMA (`Backend Proxy` bercache), modul **Geo-Parser Haversine**, **Generator Artikel SOP Baku PVMBG**, tabel **Verifikasi Integritas Data (`4/4 Parameter`)**, serta panel penerbitan operator berautentikasi `X-Operator-Token`.

---

## 3. Keamanan & Kepatuhan MAGMA API Hackathon 2026

| Ketentuan | Implementasi di VolcaAlert |
| :--- | :--- |
| **Kredensial Backend-Only (`Pasal 2.5`)** | `MAGMA_APP_ID`, `MAGMA_SECRET_KEY`, dan `MAGMA_BEARER_TOKEN` hanya dibaca di server lewat `.env` / Vercel Environment Variables (diblokir dari Git lewat `.gitignore`). |
| **Batas Login 1x/Jam & Cache (`Pasal 3.2 & 3.4`)** | Reuse token otomatis dengan cache persisten `.magma_token_cache.json` (maks 1 login per 3.600 dtk), dukungan `MAGMA_BEARER_TOKEN`, cache data TTL `>= 60 dtk`, dan batas polling `>= 10 dtk`. |
| **Keamanan Aplikasi (`Pasal 7.1 & 7.2`)** | Demo online berjalan di **HTTPS** (`volca-alert.vercel.app`), header keamanan HTTP (`X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`), endpoint penerbitan wajib `X-Operator-Token` (`401` jika tidak valid), dan hasil audit `pip-audit` **0 kerentanan** ([SECURITY_AUDIT.md](SECURITY_AUDIT.md)). |
| **Atribusi & Etika Data (`Pasal 8.1–8.6`)** | Mencantumkan sumber `MAGMA Indonesia, PVMBG`, stempel waktu WIB, keterangan bukan kanal resmi PVMBG, logo independen **VolcaAlert**, dan larangan prediksi jam letusan. |
| **Mode Data (`demo` vs `live`)** | Mendukung `MAGMA_MODE=demo` (katalog lokal 68 gunung di `app/volcano_catalog.py`, ditandai badge **Mode Simulasi**) dan `MAGMA_MODE=live` untuk menarik data langsung dari API MAGMA dengan kredensial resmi. |

---

## 4. Daftar Komponen Open Source (Pasal 10)

| Komponen | Teknologi / Library | Sumber | Lisensi |
| :--- | :--- | :--- | :--- |
| **Backend API & Proxy** | Python, FastAPI, Uvicorn, HTTPX, Pydantic | https://fastapi.tiangolo.com | MIT / BSD-3-Clause |
| **Generator Poster Peta PNG** | Pillow + OpenStreetMap Tiles (paralel `asyncio`) | https://python-pillow.org / https://openstreetmap.org | MIT-CMU / ODbL |
| **Peta Interaktif & Layer** | Leaflet.js + OSM + OpenTopoMap + Esri Imagery | https://leafletjs.com / https://opentopomap.org | BSD-2-Clause / ODbL / CC-BY-SA |
| **Mesin Geo-Parser & Mitigasi** | Deterministic SOP PVMBG Engine (`app/mitigation_engine.py`) | Internal VolcaAlert | MIT |
| **Adapter Notifikasi (Pluggable)** | Web/PWA, RSS 2.0 (`/feed.xml`), ntfy.sh, Matrix, Gammu SMS | https://ntfy.sh / https://matrix.org / https://wammu.eu | Apache-2.0 / GPL-2.0 |

---

## 5. Struktur Repositori & Endpoint API

```text
VolcaAlert/
├── app/
│   ├── main.py                # FastAPI server, security headers, & seluruh endpoint API
│   ├── magma_client.py        # Backend proxy API MAGMA, token cache 1 jam, & atribusi Pasal 8.1
│   ├── volcano_catalog.py     # Katalog referensi 68 gunung api aktif Tipe A Indonesia (mode demo)
│   ├── mitigation_engine.py   # Geo-Parser Haversine + Generator Artikel SOP PVMBG + Verifikasi 4/4
│   ├── poster_generator.py    # Generator poster peta OpenStreetMap + zona BPPTKG (PNG paralel)
│   ├── notifiers.py           # Pluggable open-source notification adapters
│   └── static/                # Frontend Civic Daylight (index.html) & logo VolcaAlert (SVG)
├── assets/                    # Aset logo independen VolcaAlert (SVG & PNG)
├── vercel.json                # Konfigurasi deployment Serverless Python ke Vercel
├── requirements.txt           # Dependensi open source terverifikasi (0 CVE)
├── SECURITY_AUDIT.md          # Laporan audit dependensi pip-audit (Pasal 7.2)
├── DESIGN.md                  # Dokumentasi sistem desain Civic Daylight & warna 4-level BPPTKG
├── .env.example               # Template konfigurasi environment (tanpa kredensial asli)
└── .gitignore                 # Mengecualikan .env, .magma_token_cache.json, dan folder video lokal
```

### Endpoint Utama
- `GET /` — Antarmuka web utama **VolcaAlert** (mendukung `/?volcano=<id>`)
- `GET /api/health` — Status layanan, mode (`demo`/`live`), dan diagnostik koneksi aman
- `GET /api/volcanoes` — Daftar 68 gunung api aktif Tipe A Indonesia
- `GET /api/history` — Ringkasan level nasional & riwayat rilis lintas gunung
- `GET /api/dashboard?volcano=<id>` — Payload lengkap VAR, jarak desa, artikel mitigasi, FAQ, dan verifikasi `4/4`
- `GET /api/poster.png?volcano=<id>` — Poster peta bahaya PNG resolusi `900x740` (OpenStreetMap + zona BPPTKG)
- `GET /feed.xml` — Umpan RSS 2.0 artikel mitigasi gunung api
- `POST /api/operator/broadcast?volcano=<id>` — Penerbitan saluran terproteksi header `X-Operator-Token`

---

## 6. Cara Menjalankan Lokal & Deploy ke Vercel

### Menjalankan Secara Lokal
1. Salin `.env.example` menjadi `.env` (biarkan `MAGMA_MODE=demo` untuk uji cepat, atau isi kredensial resmi MAGMA untuk `MAGMA_MODE=live`).
2. Pasang dependensi:
   ```bash
   pip install -r requirements.txt
   ```
3. Jalankan server FastAPI:
   ```bash
   uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
   ```
4. Buka `http://127.0.0.1:8000` (atau `/docs` untuk dokumentasi OpenAPI/Swagger).

### Deploy ke Vercel
1. Import repositori `rivzee/VolcaAlert` di Vercel Dashboard (konfigurasi routing sudah otomatis terbaca dari `vercel.json`).
2. Atur Environment Variables di **Settings -> Environment Variables**:
   - `MAGMA_MODE` (`demo` atau `live`)
   - `OPERATOR_ADMIN_TOKEN` (isi token acak pilihan Anda)
   - `MAGMA_API_BASE_URL`, `MAGMA_APP_ID`, `MAGMA_SECRET_KEY`, dan opsional `MAGMA_BEARER_TOKEN` (untuk mode `live`)
3. Klik **Deploy** — aplikasi langsung berjalan dengan HTTPS.

---

## 7. Transparansi Penggunaan Asisten AI Saat Pengembangan (Pasal 9)

Sesuai **Bagian 9 Ketentuan Teknis MAGMA API Hackathon 2026**, tahap pengembangan repositori ini dibantu oleh:
- **Google Antigravity (AI Coding & Design Assistant):** Digunakan pada tahap pengembangan untuk penyusunan kode, tata letak antarmuka, audit keamanan/kontras, dan penulisan dokumentasi.
- **Runtime Aplikasi:** Aplikasi **VolcaAlert** yang dijalankan pengguna bersifat **100% deterministik (tanpa AI/LLM eksternal)** sehingga bebas risiko halusinasi.
