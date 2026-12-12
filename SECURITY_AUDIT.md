# Laporan Pemindaian Kerentanan Dependensi & Keamanan (Pasal 7)

Dokumen ini merupakan lampiran resmi pemindaian kerentanan dependensi untuk **MAGMA API Hackathon 2026** sesuai **Ketentuan Teknis dan Keamanan Bagian 7.2**.

## 1. Hasil Pemindaian `pip-audit`

- **Tanggal Pemindaian:** 12 Desember 2026
- **Perintah:** `python -m pip_audit -r requirements.txt --no-deps --disable-pip --progress-spinner off`
- **Status Akhir:** **`No known vulnerabilities found` (0 Kerentanan)**

### Daftar Dependensi Terverifikasi (`requirements.txt`)

| Paket | Versi | Lisensi Open Source | Status `pip-audit` |
| :--- | :--- | :--- | :--- |
| `fastapi` | `0.136.0` | MIT | Aman (0 kerentanan) |
| `uvicorn` | `0.45.0` | BSD-3-Clause | Aman (0 kerentanan) |
| `httpx` | `0.28.1` | BSD-3-Clause | Aman (0 kerentanan) |
| `pydantic` | `2.13.3` | MIT | Aman (0 kerentanan) |
| `python-dotenv` | `1.2.4` | BSD-3-Clause | Aman (diperbarui dari `1.0.1` untuk menutup `PYSEC-2026-2270`) |
| `pillow` | `13.0.0` | MIT-CMU (HPND) | Aman (diperbarui dari `11.1.0` untuk menutup CVE-2026-*) |

## 2. Ringkasan Kepatuhan Keamanan Aplikasi (Pasal 2, 3, & 7.1)

1. **Isolasi Kredensial:** `MAGMA_APP_ID`, `MAGMA_SECRET_KEY`, dan `OPERATOR_ADMIN_TOKEN` hanya dibaca dari `.env` di sisi server backend (tidak pernah dicantumkan di kode sumber/frontend/Git; `.env` dikecualikan lewat `.gitignore` dan `.env.example` disertakan).
2. **Autentikasi Endpoint Administrasi:** Endpoint `POST /api/operator/broadcast` mewajibkan header `X-Operator-Token` dan mengembalikan `401 Unauthorized` jika token kosong atau tidak valid.
3. **Cache & Batas Polling:** Login API MAGMA dibatasi maksimal 1x/jam dengan penyimpanan token aman; cache respons minimal 10 detik (>= 3 detik) dilengkapi stempel waktu pembaruan.
4. **HTTP Security Headers:** Middleware FastAPI menambahkan `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, dan `Referrer-Policy: strict-origin-when-cross-origin` pada setiap respons.
5. **Minimal Attack Surface:** Tidak ada fungsi unggah berkas publik tanpa autentikasi dan seluruh input parameter divalidasi ketat.

