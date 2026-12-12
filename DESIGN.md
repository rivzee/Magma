# SIAGA MAGMA: Design Direction & System

## 1. Identitas & Tujuan Produk
**SIAGA MAGMA** adalah sistem penerjemah dan akselerator peringatan dini gunung api yang mengambil data resmi **API MAGMA Indonesia (PVMBG, Badan Geologi, Kementerian ESDM)**, mengonversinya melalui pipeline **Agentic AI 3 tahap dengan guardrail anti-halusinasi**, dan menyalurkannya kepada warga lereng gunung via **WhatsApp** dengan **auto-failover SMS 2G** saat jaringan internet terputus.

- **Prinsip Utama:** AI bertindak sebagai penerjemah bahasa teknis kebencanaan menjadi instruksi mitigasi yang mudah dipahami warga, **bukan** peramal waktu letusan. Seluruh angka status, radius bahaya, dan arah sektoral wajib cocok 100% dengan rilis resmi PVMBG.

---

## 2. Sistem Tema Terpadu: Civic Daylight (R-21)
Seluruh 4 layar menggunakan permukaan **Civic Daylight** ber kontras tinggi agar seragam sebagai portal kebencanaan resmi ESDM/PVMBG dan mudah dibaca baik di ruang kendali maupun di layar ponsel luar ruangan:

1. **Operator Command Center (Frame 1: Civic Daylight Dashboard)**
   - **Alasan:** Memudahkan pembacaan tabel verifikasi *Fact-Checker*, peta kartografi KRB terang, serta indikator status PVMBG tanpa kelelahan visual dan seragam dengan aplikasi warga.
   - **Token Permukaan:** Base `#F1F5F9`, Card `#FFFFFF`, Data Row `#F8FAFC`, Border `#CBD5E1` / `#E2E8F0`, Teks Utama `#0F172A`, Teks Sekunder `#334155` / `#475569`.

2. **Layar Warga Mobile (Frame 2, 3, 4: High-Contrast Daylight)**
   - **Alasan:** Warga membaca peringatan di luar ruangan, di bawah terik matahari, atau saat bergerak evakuasi menggunakan ponsel hemat daya. Latar terang dengan kontras tinggi memastikan keterbacaan instan dalam 5 detik.
   - **Token Permukaan:** Base `#F8FAFC`, Card `#FFFFFF`, Border `#CBD5E1`, Teks Utama `#0F172A`, Teks Sekunder `#475569`.

---

## 3. Token Warna Resmi 4 Level Gunung Api BPPTKG / PVMBG (WCAG AA Verified)
Mengacu langsung pada standar visual **BPPTKG (Badan Penyelidikan dan Pengembangan Teknologi Kebencanaan Geologi) / PVMBG** lengkap dengan lencana lingkaran angka Romawi (`I`, `II`, `III`, `IV`), disesuaikan agar setiap teks memenuhi standar kontras WCAG AA:

| Level PVMBG | Emblem Romawi (BPPTKG) | Light Surface (Bg / Text / Border) | Solid CTA (Bg / Text) |
| :--- | :--- | :--- | :--- |
| **Level I (Normal)** | `I` (`#3F9C35` + `#FFFFFF`) | `#EAF9E8` / `#1F6B18` / `#3F9C35` | `#3F9C35` / `#FFFFFF` |
| **Level II (Waspada)** | `II` (`#E5B822` + `#0F172A`) | `#FEFCE8` / `#854D0E` / `#E5B822` | `#E5B822` / `#0F172A` |
| **Level III (Siaga)** | `III` (`#EA6A1A` + `#FFFFFF`) | `#FFF3EB` / `#9A3412` / `#EA6A1A` | `#C2410C` / `#FFFFFF` (5.18:1) |
| **Level IV (Awas)** | `IV` (`#A32C24` + `#FFFFFF`) | `#FEF2F2` / `#991B1B` / `#D9383E` | `#B91C1C` / `#FFFFFF` |

---

## 4. Tipografi (Built-in FigCraft Fonts)
Menggunakan font bawaan FigCraft agar rendering lintas perangkat dan CLI `--no-system-fonts` konsisten 100%:
- **`Open Sans`:** Tipografi utama UI operasional dan pesan warga (x-height tinggi, keterbacaan jelas pada ukuran kecil di layar ponsel).
- **`Merriweather`:** Judul editorial pada halaman *Artikel Bahaya & Panduan Mitigasi* (Frame 3) untuk menghadirkan wibawa buletin resmi yang tenang dan tidak sensasional.
- **`Liberation Mono`:** Khusus untuk payload mesin, koordinat geografis, stempel waktu VAR, dan penghitung karakter GSM-7 (`137/160`).

---

## 5. Arsitektur 6 Layar Alur Demo Hackathon (3 Desktop + 3 Mobile)
1. **`01 - Command Center & Agentic Guardrail` (1440 x 1000):** Tab 1 — Input JSON API MAGMA + radar sektoral 6 km BD-TL & seismogram + rantai 3 agen bernomor (`01 -> 02 -> 03`) dengan konektor aliran data + kartu *Preview Draf WA & Artikel AI* (*Human-in-the-Loop* Piket BPBD) + antrean distribusi WA & auto-failover SMS.
2. **`01B - Distribusi WA & SMS` (1440 x 1000):** Tab 2 — Tabel log pengiriman 6 desa KRB dengan filter zona/failover, inspektor timeline *Auto-Failover SMS 2G* Desa Klatanlo, aturan failover GSM-7, dan riwayat artikel AI terverifikasi PVMBG.
3. **`01C - Peta Zona KRB` (1440 x 1000):** Tab 3 — Peta operasional geospasial layar penuh (KRB I/II/III, irisan sektoral 6 km BD-TL, alur sungai lahar hujan, rute evakuasi, status BTS per desa) + kontrol layer & inspektor desa terpilih.
4. **`02 - WhatsApp Siaga & Auto-Failover SMS` (390 x 1000):** Pesan siaga Lapis-1 (5 detik baca), cuplikan artikel AI terverifikasi VAR PVMBG, cek lokasi *Share Location* zona KRB, *input bar* WhatsApp dengan tombol cepat `Kirim GPS`, serta laci simulasi SMS 2G cerah 137/160 karakter.
5. **`03 - Artikel Bahaya & Panduan Mitigasi` (390 x 1000, Scrollable):** Halaman artikel web dengan *sticky header* (`< Kembali ke WA`) dan *sticky action bar* bawah serta area isi *vertical scroll* berisi terjemahan bahasa awam istilah kegempaan PVMBG, peta vektor radius 5 km, sektoral 6 km, jalur sungai lahar, rute evakuasi aman, kartu *Posko Pengungsian*, *Checklist Persiapan Mengungsi*, dan *Riwayat Rilis Resmi PVMBG*.
6. **`04 - Registrasi Warga & Cek Zona KRB` (390 x 1000):** Pendaftaran nomor HP warga berbasis GPS/desa, status zona KRB otomatis, toggle SMS 2G cadangan, serta pilihan kategori penerima (Warga Desa / Perangkat) dan ambang notifikasi `SIAGA+` (Level III & IV).
