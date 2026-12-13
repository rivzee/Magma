# VolcaAlert

**Sistem Notifikasi & Artikel Mitigasi Gunung Api Berbasis Agentic AI (Open Source)**  
*Karya Peserta MAGMA API Hackathon 2026 — Tema: Geological Disaster Resilience*

> **Atribusi Sumber & Disclaimer (Pasal 8.1 & 8.5):**  
> Sumber data kebencanaan pada aplikasi ini berasal dari **MAGMA Indonesia, PVMBG** (Pusat Vulkanologi dan Mitigasi Bencana Geologi, Badan Geologi, Kementerian ESDM). **Aplikasi ini bersifat independen, bukan merupakan kanal peringatan resmi PVMBG**, tidak mengubah atau menafsirkan ulang tingkat aktivitas gunung api resmi, dan **tidak memprediksi jam letusan**.

---

## 1. Permasalahan yang Diselesaikan

1. **Kesenjangan Bahasa Teknis ke Bahasa Awam:** Laporan resmi aktivitas gunung api (VAR/VONA, kegempaan vulkanik dalam, tremor, radius sektoral KRB III) sangat akurat secara ilmiah, namun warga desa membutuhkan panduan tindakan cepat dalam bahasa sehari-hari saat situasi darurat.
2. **Kerentanan Jaringan Internet Saat Erupsi:** Saluran pesan berbasis internet (WhatsApp/Web) sering gagal terkirim ketika menara BTS data di lereng gunung terganggu atau listrik padam, sehingga dibutuhkan jalur cadangan seluler **SMS 2G (GSM-7 <= 160 karakter)** yang aktif otomatis.
3. **Risiko Halusinasi AI pada Informasi Bencana:** Penggunaan AI generatif untuk kebencanaan wajib dikunci dengan *guardrail* ketat agar angka radius, tingkat aktivitas, dan arah sektoral tetap 100% identik dengan data API MAGMA.

---

## 2. Fitur Utama & Cara Kerja Sistem

### Alur 3-Stage Agentic AI + Deterministic Guardrail
1. **01. Watcher & Geo-Parser Agent:** Memantau pembaruan API MAGMA melalui *backend proxy* bercache, lalu memetakan radius steril dan sektor bahaya ke daftar desa terdampak.
2. **02. Geo-RAG Mitigation Writer Agent:** Menerjemahkan data teknis PVMBG menjadi:
   - **Lapis-1 (Pesan Siaga 5 Detik):** Ringkasan bahaya, jarak aman, dan tindakan segera untuk warga.
   - **Lapis-2 (Artikel Bahaya & Panduan Mitigasi):** Penjelasan bahasa awam, peta area bahaya, checklist persiapan mengungsi, lokasi posko aman, dan dukungan simpan offline.
3. **03. Fact-Checker Validator Agent:** Menguji silang 4 parameter wajib (*Tingkat Status, Radius Utama, Zona Sektoral, Larangan Klaim Jam Letusan*) terhadap payload JSON MAGMA. Jika ditemukan selisih sekecil apa pun, sistem membatalkan draf AI dan otomatis mengirim **Template Baku PVMBG (*Deterministic Fallback*)**.

### Distribusi Multi-Kanal Adaptif & Tanya-Jawab 2 Arah
- **Command Center Operator (`01`, `01B`, `01C`):** Pemantauan payload VAR, log pengiriman per desa, pemicu kirim ulang SMS 2G, dan peta operasional 4-zona KRB berbasis skala warna PVMBG/BPPTKG.
- **Layar Warga (`02`, `03`, `04`):** Peringatan 5 detik, cek zona bahaya lewat GPS, tanya-jawab 2 arah berbasis SOP PVMBG (mis. panduan evakuasi saat hujan abu), artikel mitigasi yang dapat digulir & disimpan offline, serta **Auto-Failover SMS 2G** saat pengiriman berbasis internet timeout > 120 detik.

---

## 3. Pemanfaatan & Keamanan API MAGMA

Dirancang mengikuti **Ketentuan Teknis dan Keamanan MAGMA API Hackathon 2026**:
- **Backend-Only Credentials:** `App ID`, `Secret Key`, dan `Bearer Token` hanya disimpan di sisi server melalui environment variable (`.env`, tidak pernah masuk ke kode klien maupun repositori Git; contoh konfigurasi tersedia di `.env.example`).
- **Token Reuse & Rate Limit Compliance:** Autentikasi login API dibatasi maksimal 1 permintaan per jam dengan penyimpanan token aman, disertai *cache* data dengan stempel waktu pembaruan dan interval polling >= 3 detik.
- **Atribusi & Akurasi Wajib:** Setiap tampilan kebencanaan mencantumkan sumber `"MAGMA Indonesia, PVMBG"`, waktu rilis/pembaruan data, serta keterangan bahwa aplikasi bukan kanal peringatan resmi PVMBG.

---

## 4. Rencana Stack & Daftar Komponen Open Source (Pasal 10)

Seluruh komponen *runtime* dirancang berbasis **open source** berlisensi jelas, dengan arsitektur *pluggable adapter* untuk kanal notifikasi (memenuhi Pasal 10.5):

| Komponen | Teknologi / Library | Sumber | Lisensi |
| :--- | :--- | :--- | :--- |
| **LLM / Agentic Runtime** | Ollama / vLLM + Qwen 2.5 / Llama 3.1 | https://ollama.com / Hugging Face | MIT / Apache-2.0 |
| **Backend API & Proxy** | Python + FastAPI + Uvicorn | https://fastapi.tiangolo.com | MIT / BSD-3-Clause |
| **Database & Geo-RAG** | PostgreSQL + PostGIS + pgvector | https://www.postgresql.org | PostgreSQL / GPL-2.0 |
| **Cache Layer** | Valkey / Redis | https://valkey.io | BSD-3-Clause |
| **Peta Geospasial KRB** | Leaflet.js / MapLibre GL + OpenStreetMap | https://leafletjs.com / osm.org | BSD-2-Clause / ODbL |
| **Notifikasi Open Source (Default)** | Matrix (Element) + ntfy.sh / Web Push (VAPID) | https://matrix.org / https://ntfy.sh | Apache-2.0 |
| **Adapter WhatsApp (Opsional)** | Evolution API / Baileys | https://github.com/EvolutionAPI | Apache-2.0 / MIT |
| **Auto-Failover SMS 2G** | Gammu / Jasmin SMS Gateway | https://wammu.eu / https://jookies.net | GPL-2.0 / Apache-2.0 |
| **Tipografi UI** | Open Sans, Merriweather, Liberation Mono | Font Open Source (OFL / Apache-2.0) | Apache-2.0 / SIL OFL |

---

## 5. Struktur Repositori & Cara Mencoba Prototipe

```text
VolcaAlert/
├── app/                       # Backend FastAPI, katalog 68 gunung api Tipe A, generator poster OpenStreetMap PNG, & frontend Civic Daylight
├── SECURITY_AUDIT.md          # Laporan pemindaian dependensi pip-audit (0 kerentanan, Pasal 7.2)
├── requirements.txt           # Daftar dependensi open source terverifikasi
├── .env.example               # Contoh konfigurasi environment (tanpa kredensial asli)
├── magma-siaga.figcraft       # File desain & prototipe interaktif (FigCraft)
├── DESIGN.md                  # Dokumentasi Design System Civic Daylight & skala warna 4-level PVMBG/BPPTKG
├── exports/
│   └── prototype-demo.html    # Prototipe interaktif offline
├── assets/                    # Logo independen VolcaAlert (SVG/PNG)
└── .gitignore                 # Mengecualikan video lokal, .env, dan cache build
```

### Cara Menjalankan Aplikasi Web Open Source (Lokal)
1. Salin `.env.example` menjadi `.env` (biarkan `MAGMA_MODE=demo` untuk uji langsung, atau isi `MAGMA_APP_ID` & `MAGMA_SECRET_KEY` untuk mode `live`).
2. Pasang dependensi open source:
   ```bash
   pip install -r requirements.txt
   ```
3. Jalankan server FastAPI:
   ```bash
   uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
   ```
4. Buka `http://127.0.0.1:8000` di browser (atau `/docs` untuk dokumentasi OpenAPI/Swagger).

### Cara Membuka Prototipe Desain FigCraft
1. **Langsung di Browser (Tanpa Instalasi):** Buka file `exports/prototype-demo.html` menggunakan Chrome/Edge/Firefox.
2. **Di FigCraft Desktop:** Buka file `magma-siaga.figcraft`, lalu klik tombol **Present** (`Ctrl + Alt + Enter`) untuk mencoba 37 interaksi prototipe (*Demo 1: Operator BPBD* & *Demo 2: Warga ke Artikel Mitigasi*).

---

## 6. Transparansi Penggunaan Asisten AI (Pasal 9)

Sesuai **Bagian 9 Ketentuan Teknis MAGMA API Hackathon 2026**, pengembangan repositori ini memanfaatkan alat bantu pengembangan berikut:
- **Google Antigravity (AI Coding & Design Assistant):** Digunakan untuk membantu perancangan arsitektur sistem, penyusunan dokumen *Design System* (`DESIGN.md`), otomasi tata letak prototipe melalui FigCraft MCP, audit aksesibilitas kontras (WCAG AA), dan penyusunan dokumentasi ini.
- Seluruh hasil rancangan, logika *guardrail*, dan kepatuhan lisensi telah ditinjau dan dipertanggungjawabkan sepenuhnya oleh tim peserta.
