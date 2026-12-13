# VolcaAlert

**Portal Saluran Siaga, Poster Peta Bahaya, & Artikel Mitigasi Gunung Api Indonesia (Open Source, Deterministik Tanpa AI)**  
*Karya Peserta MAGMA API Hackathon 2026 | Tema: Geological Disaster Resilience*

> **Atribusi Sumber & Disclaimer (Pasal 8.1 & 8.5):**  
> Sumber data kebencanaan pada aplikasi ini berasal dari **MAGMA Indonesia, PVMBG** (Pusat Vulkanologi dan Mitigasi Bencana Geologi, Badan Geologi, Kementerian ESDM). **Aplikasi ini bersifat independen, bukan merupakan kanal peringatan resmi PVMBG**, tidak mengubah atau menafsirkan ulang tingkat aktivitas gunung api resmi, dan **tidak memprediksi jam letusan**.

---

## 1. Permasalahan yang Diselesaikan

1. **Kesenjangan Bahasa Teknis ke Bahasa Awam:** Laporan resmi aktivitas gunung api (VAR/VONA, kegempaan vulkanik dalam, tremor, radius sektoral KRB III) sangat akurat secara ilmiah, namun warga desa membutuhkan panduan tindakan cepat, peta visual yang jelas, dan penjelasan bahasa sehari-hari saat situasi darurat.
2. **Nol Risiko Halusinasi pada Informasi Bencana:** Alih-alih memakai AI generatif yang rawan halusinasi angka atau bergantung pada API berbayar, **VolcaAlert** memakai **mesin deterministik berbasis SOP PVMBG/BNPB** sehingga 100% angka status, radius, dan arah sektoral identik dengan payload resmi API MAGMA.
3. **Akses Lintas Kanal & Lintas Gunung Nusantara:** Menyediakan saluran siaran 1-arah ala WhatsApp Channel lengkap dengan poster peta OpenStreetMap PNG otomatis, portal artikel mitigasi mendalam + FAQ warga, direktori & riwayat **68 gunung api aktif Tipe A Indonesia**, RSS 2.0 feed, serta pratinjau **SMS 2G (GSM-7 <= 160 karakter)** untuk pengembangan wilayah minim internet.

---

## 2. Fitur Utama & Alur Kerja Sistem

### Alur Konversi Deterministik (Tanpa AI)
1. **1. Backend Proxy API MAGMA:** Mengambil data VAR/VONA melalui *backend proxy* bercache (`>= 10 detik`, login maksimal 1x/jam) dengan kredensial terisolasi di `.env`.
2. **2.1 Geo-Parser Haversine:** Menghitung jarak pasti dari koordinat kawah ke desa/pemukiman sekitar dan memetakan zona bahaya (`KRB III`, `KRB II`, `Zona Posko`).
3. **2.2 Generator Artikel SOP PVMBG & Poster Peta PNG:**
   - **Poster Peta Bahaya PNG (`/api/poster.png`):** Dihasilkan otomatis dari tile OpenStreetMap + ring zona BPPTKG + sektor bahaya.
   - **Saluran Siaran 1-Arah (ala WhatsApp Channel):** Ringkasan bahaya 5 detik, poster peta, tautan artikel, dan tombol *Teruskan ke WhatsApp*.
   - **Artikel Mitigasi 9 Bagian + FAQ Warga:** Menjelaskan arti status level, makna data kegempaan/tremor/kolom abu, ancaman primer & sekunder, tindakan per zona jarak, perlindungan kesehatan/air/atap, posko & checklist tas siaga, tanya-jawab praktis warga, serta kronologi rilis.
4. **2.3 Verifikasi Integritas Data (4/4 Parameter):** Uji otomatis antara payload JSON MAGMA dengan teks yang diterbitkan (*Tingkat Status, Radius Utama, Zona Sektoral, Kepatuhan Pasal 8.3*).
5. **3. Direktori & Riwayat Nusantara (68 Gunung):** Peta interaktif sebaran 68 gunung api aktif Tipe A Indonesia, filter wilayah/status, serta linimasa riwayat nasional.

---

## 3. Pemanfaatan & Keamanan API MAGMA

Dirancang mengikuti **Ketentuan Teknis dan Keamanan MAGMA API Hackathon 2026**:
- **Backend-Only Credentials:** `App ID`, `Secret Key`, dan `Bearer Token` hanya disimpan di server melalui `.env` (contoh konfigurasi tersedia di `.env.example`, tidak pernah masuk ke kode klien atau Git).
- **Token Reuse & Rate Limit Compliance:** Autentikasi login API dibatasi maksimal 1 permintaan per jam dengan penyimpanan token aman, disertai *cache* data dengan stempel waktu pembaruan dan interval polling >= 10 detik.
- **Keamanan Dependensi & Endpoint:** Diaudit dengan `pip-audit` (**0 kerentanan**, lihat `SECURITY_AUDIT.md`), header keamanan HTTP (`nosniff`, `X-Frame-Options: DENY`), serta autentikasi `X-Operator-Token` pada endpoint penerbitan.

---

## 4. Daftar Komponen Open Source (Pasal 10)

Seluruh komponen *runtime* berbasis **open source** berlisensi jelas tanpa ketergantungan API AI berbayar:

| Komponen | Teknologi / Library | Sumber | Lisensi |
| :--- | :--- | :--- | :--- |
| **Backend API & Proxy** | Python + FastAPI + Uvicorn + HTTPX | https://fastapi.tiangolo.com | MIT / BSD-3-Clause |
| **Generator Poster Peta PNG** | Pillow + OpenStreetMap Tiles | https://python-pillow.org / osm.org | MIT-CMU / ODbL |
| **Peta Interaktif KRB** | Leaflet.js + OpenStreetMap | https://leafletjs.com / osm.org | BSD-2-Clause / ODbL |
| **Mesin Mitigasi & Geo-Parser** | Deterministic Python SOP PVMBG Engine | Internal (`app/mitigation_engine.py`) | MIT |
| **Notifikasi Open Source** | RSS 2.0 (`/feed.xml`), ntfy.sh, Matrix, Web Push | https://ntfy.sh / https://matrix.org | Apache-2.0 |
| **Pratinjau SMS 2G (Roadmap)** | Gammu / Jasmin SMS Gateway | https://wammu.eu / https://jookies.net | GPL-2.0 / Apache-2.0 |

---

## 5. Struktur Repositori & Cara Menjalankan

```text
VolcaAlert/
├── app/
│   ├── main.py                # FastAPI server, RSS 2.0, security headers, & operator broadcast
│   ├── magma_client.py        # Backend-only MAGMA API proxy + TTL cache + atribusi Pasal 8.1
│   ├── volcano_catalog.py     # Katalog 68 gunung api aktif Tipe A Indonesia & riwayat nasional
│   ├── mitigation_engine.py   # Geo-Parser Haversine + Generator Artikel SOP PVMBG + Verifikasi 4/4 (Tanpa AI)
│   ├── poster_generator.py    # Generator poster peta OpenStreetMap + zona BPPTKG (PNG)
│   ├── notifiers.py           # Pluggable open-source notification adapters
│   └── static/                # Frontend Civic Daylight & logo independen VolcaAlert
├── SECURITY_AUDIT.md          # Laporan pemindaian dependensi pip-audit (0 kerentanan, Pasal 7.2)
├── requirements.txt           # Daftar dependensi open source terverifikasi
├── .env.example               # Contoh konfigurasi environment (tanpa kredensial asli)
├── DESIGN.md                  # Dokumentasi Design System Civic Daylight & skala warna 4-level BPPTKG
└── assets/                    # Logo independen VolcaAlert (SVG/PNG)
```

### Cara Menjalankan Aplikasi Web (Lokal)
1. Salin `.env.example` menjadi `.env` (biarkan `MAGMA_MODE=demo` untuk uji langsung, atau isi `MAGMA_APP_ID` & `MAGMA_SECRET_KEY` untuk mode `live`).
2. Pasang dependensi open source:
   ```bash
   pip install -r requirements.txt
   ```
3. Jalankan server FastAPI:
   ```bash
   uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
   ```
4. Buka `http://127.0.0.1:8000` di browser (atau `/docs` untuk Swagger UI).

---

## 6. Transparansi Penggunaan Asisten AI Saat Pengembangan (Pasal 9)

Sesuai **Bagian 9 Ketentuan Teknis MAGMA API Hackathon 2026**, pengembangan repositori ini memanfaatkan alat bantu pengembangan berikut:
- **Google Antigravity (AI Coding & Design Assistant):** Digunakan pada tahap pengembangan untuk perancangan arsitektur, dokumentasi *Design System* (`DESIGN.md`), audit aksesibilitas kontras (WCAG AA), dan penulisan kode/dokumentasi. Aplikasi *runtime* **VolcaAlert** sendiri berjalan 100% deterministik tanpa memanggil layanan AI eksternal.
