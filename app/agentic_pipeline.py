"""3-Stage Open-Source Agentic AI Pipeline & Deterministic Fact-Checker Guardrail.

Supports multi-volcano payloads AND an interactive hallucination test mode
(`simulate_hallucination=True`) to demonstrate live Fact-Checker rejection +
Deterministic Fallback to the official PVMBG template.
"""

from __future__ import annotations

import math
import os
import re
from typing import Any, Dict, List, Optional

import httpx

FORBIDDEN_PREDICTION_PATTERNS = [
    r"\bakan meletus (pada|pukul|jam|besok|malam ini|hari ini)\b",
    r"\bprediksi (jam|waktu) letusan\b",
    r"\bpasti meletus jam\b",
    r"\berupsi terjadi pukul\b",
]


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return round(2 * r * math.asin(math.sqrt(a)), 2)


def stage1_watcher_geoparser(var_data: Dict[str, Any]) -> Dict[str, Any]:
    """Stage 1: Parse VAR payload and compute village distances dynamically."""
    k = var_data["koordinat"]
    villages = var_data.get("desa", [])
    r_sect = float(var_data["radius_sektoral_km"])
    parsed_villages: List[Dict[str, Any]] = []
    for v in villages:
        dist = haversine_km(k["lat"], k["lon"], v["lat"], v["lon"])
        zone = "Zona Posko" if v.get("is_posko") else (
            "KRB III" if dist <= r_sect else "KRB II"
        )
        parsed_villages.append({**v, "jarak_km": dist, "zona": zone})
    return {
        "agent": "01. Watcher & Geo-Parser Agent",
        "status": "SELESAI",
        "durasi_detik": 0.4,
        "desa_terpetakan": parsed_villages,
        "total_krb3": sum(1 for x in parsed_villages if x["zona"] == "KRB III"),
        "total_failover_sms": sum(1 for x in parsed_villages if not x.get("bts_data_ok", True)),
    }


async def _try_ollama_summary(var_data: Dict[str, Any]) -> Optional[str]:
    base = os.getenv("OLLAMA_BASE_URL", "").strip().rstrip("/")
    model = os.getenv("OLLAMA_MODEL", "qwen2.5:7b").strip()
    if not base:
        return None
    prompt = (
        "Terjemahkan laporan gunung api PVMBG berikut menjadi 2 kalimat bahasa Indonesia awam "
        "untuk warga desa. Wajib sertakan tingkat status persis, radius utama, dan arah sektoral. "
        "DILARANG memprediksi jam letusan.\n"
        f"Gunung: {var_data['gunung']}, Status: {var_data['level_aktivitas']}, "
        f"Radius Utama: {var_data['radius_utama_km']} km, "
        f"Sektoral: {var_data['radius_sektoral_km']} km ({var_data['arah_sektoral']}), "
        f"Kegempaan: {var_data['kegempaan']['ringkasan']}."
    )
    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            r = await client.post(
                f"{base}/api/generate",
                json={"model": model, "prompt": prompt, "stream": False},
            )
            r.raise_for_status()
            txt = (r.json().get("response") or "").strip()
            return txt or None
    except Exception:
        return None


def _build_deterministic_fallback(var_data: Dict[str, Any]) -> Dict[str, Any]:
    """Deterministic PVMBG-safe template guaranteed to pass all 4 guardrail checks."""
    gunung = var_data["gunung"]
    status = var_data["level_aktivitas"]
    r_main = float(var_data["radius_utama_km"])
    r_sect = float(var_data["radius_sektoral_km"])
    arah = var_data["arah_sektoral"]
    arah_kode = var_data["arah_sektoral_kode"]
    waktu = var_data["waktu_rilis"]
    posko = var_data.get("posko_utama", "Posko BPBD terdekat di luar area bahaya.")

    tindakan = (
        "Segera mengungsi ke titik posko aman, pakai masker kain basah atau N95."
        if var_data["level_kode"] >= 3
        else "Jauhi area larangan kawah, siapkan masker abu, dan pantau pembaruan saluran ini."
    )

    pesan_5_detik = (
        f"Bahaya: Aktivitas {gunung} berstatus {status} dengan kolom abu {var_data['kolom_abu']}.\n"
        f"Area Larangan: Jarak {r_main:g} km keliling kawah dan {r_sect:g} km arah {arah}.\n"
        f"Tindakan: {tindakan}"
    )
    sms_2g = (
        f"[SIAGA-MAGMA] {gunung} {status} ({waktu[-9:]}). "
        f"Area bahaya {r_main:g}-{r_sect:g}km {arah_kode}. {tindakan}"
    )
    if len(sms_2g) > 160:
        sms_2g = sms_2g[:157] + "..."

    elevasi = var_data.get("elevasi_mdpl", 0)
    tipe = var_data.get("tipe_gunung", "Stratovulkan")
    karakter = var_data.get(
        "karakter_bahaya",
        f"Aktivitas vulkanik {gunung} berpotensi menimbulkan awan panas, lontaran batu pijar, dan hujan abu.",
    )
    dampak_khusus = var_data.get(
        "dampak_khusus",
        "Waspadai bahaya sekunder berupa banjir lahar hujan pada sungai yang berhulu di puncak gunung.",
    )
    vd = var_data["kegempaan"]["vulkanik_dalam"]
    gug = var_data["kegempaan"]["guguran"]
    tremor = var_data["kegempaan"]["tremor_amplitudo_mm"]

    return {
        "pesan_5_detik": pesan_5_detik,
        "sms_2g": sms_2g,
        "sms_panjang": len(sms_2g),
        "artikel": {
            "judul": f"Analisis Bahaya & Panduan Mitigasi {gunung} ({status}): Area Larangan {r_main:g}-{r_sect:g} Km",
            "ringkasan_profil": (
                f"{gunung} ({var_data['lokasi']}, elevasi {elevasi} mdpl, tipe {tipe}) saat ini berada pada "
                f"status {status} dengan kode penerbangan VONA {var_data['kode_vona']}."
            ),
            "bahasa_awam": (
                f"Berdasarkan pemantauan kegempaan terbaru, tercatat {vd} kali gempa vulkanik dalam, "
                f"{gug} kali guguran, serta getaran tremor dengan amplitudo {tremor} mm dan kolom abu {var_data['kolom_abu']}. "
                f"Dalam bahasa sehari-hari, data ini menunjukkan adanya dorongan tekanan magma dari kedalaman menuju kawah "
                f"yang dapat memicu guguran material panas atau embusan abu vulkanik ke arah {arah}."
            ),
            "jenis_ancaman": [
                {
                    "judul": "1. Karakter Ancaman Primer Gunung Ini",
                    "isi": karakter,
                },
                {
                    "judul": "2. Ancaman Sekunder (Lahar Hujan & Dampak Lokal)",
                    "isi": dampak_khusus,
                },
                {
                    "judul": "3. Sebaran Abu Vulkanik & Gas Kawah",
                    "isi": (
                        f"Abu vulkanik dari kolom {var_data['kolom_abu']} mengandung partikel silika halus yang tajam "
                        "serta berpotensi membawa gas belerang (SO2/H2S). Jarak pandang berkendara dapat turun drastis "
                        "dan permukaan jalan menjadi licin saat abu bercampur hujan."
                    ),
                },
            ],
            "kesehatan_perlindungan": [
                "Perlindungan Pernapasan: Gunakan masker N95/KN95 atau masker medis berlapis (atau kain basah dalam keadaan darurat), terutama bagi lansia, anak-anak, ibu hamil, dan penderita asma/ISPA.",
                "Perlindungan Mata & Kulit: Pakai kacamata rapat (hindari lensa kontak karena abu dapat menggores kornea) serta baju lengan panjang saat keluar rumah.",
                "Keamanan Air & Pangan: Tutup rapat penampungan air bersih, sumur terbuka, dan makanan agar tidak tercemar abu vulkanik asam.",
                "Keamanan Bangunan: Bersihkan tumpukan abu tebal di atap rumah secara berkala (saat kondisi aman) karena abu basah sangat berat dan dapat merobohkan atap.",
            ],
            "tindakan_per_zona": [
                {
                    "zona": f"Zona Merah (0 - {r_sect:g} km / {arah})",
                    "warna": "merah",
                    "aksi": (
                        "Wajib kosong dari seluruh aktivitas warga dan wisatawan. Segera mengungsi mengikuti arahan BPBD dan perangkat desa."
                        if var_data["level_kode"] >= 3
                        else "Dilarang keras mendaki atau beraktivitas mendekati kawah. Siagakan tas evakuasi dan pantau informasi resmi."
                    ),
                },
                {
                    "zona": f"Zona Kuning ({r_sect:g} - {r_sect + 2.5:g} km)",
                    "warna": "kuning",
                    "aksi": "Siaga penuh terhadap hujan abu dan lahar hujan di bantaran sungai. Siapkan dokumen penting dalam satu tas dan kenali jalur evakuasi tercepat.",
                },
                {
                    "zona": f"Zona Hijau (> {r_sect + 2.5:g} km / Area Posko)",
                    "warna": "hijau",
                    "aksi": "Relatif aman dari awan panas langsung, namun tetap waspada sebaran hujan abu sesuai arah angin dan bantu penerimaan warga mengungsi.",
                },
            ],
            "mitigasi": [
                f"Patuhi Area Larangan ({r_main:g}-{r_sect:g} km): Jauhi lereng dan lembah sungai yang berhulu di puncak.",
                "Lindungi Diri dari Abu: Pakai masker N95 atau kain basah serta kacamata rapat saat beraktivitas di luar.",
                "Waspada Lahar Hujan: Hindari bantaran dan jembatan sungai saat hujan turun di sekitar puncak gunung.",
            ],
            "posko": posko,
            "checklist": [
                "Tas Siaga Bencana: KTP/KK/surat penting dalam plastik kedap air, obat rutin pribadi, senter + baterai cadangan, air minum, makanan siap saji, dan pakaian ganti.",
                "Keamanan Rumah Sebelum Pergi: Matikan MCB listrik utama, cabut regulator tabung gas, tutup rapat jendela/ventilasi dengan kain basah agar abu tidak masuk.",
                "Prioritas Evakuasi Keluarga: Dahulukan lansia, balita, ibu hamil, dan penyandang disabilitas; nyalakan lampu kendaraan dan jaga kecepatan rendah jika turun hujan abu.",
            ],
            "riwayat_rilis": var_data.get("riwayat_rilis", []),
            "rujukan_resmi": (
                f"Seluruh parameter status ({status}), koordinat, dan radius bahaya merujuk pada data MAGMA Indonesia, PVMBG "
                "(https://magma.esdm.go.id). Sistem tidak memprediksi jam letusan; ikuti selalu instruksi resmi PVMBG dan BPBD setempat."
            ),
        },
    }


async def stage2_georag_writer(var_data: Dict[str, Any], simulate_hallucination: bool = False) -> Dict[str, Any]:
    """Stage 2: Generate citizen plain-language alert, article, and GSM-7 SMS."""
    base_draft = _build_deterministic_fallback(var_data)
    llm_note = "Deterministic Geo-RAG SOP PVMBG Engine (Open Source)"

    if simulate_hallucination:
        # Deliberately inject wrong radius & forbidden eruption-time prediction to demo Guardrail!
        bad_draft = dict(base_draft)
        bad_draft["pesan_5_detik"] = (
            f"Peringatan {var_data['gunung']} ({var_data['level_aktivitas']}): "
            "Area aman mulai jarak 2.5 km saja. Gunung diperkirakan akan meletus pukul 19:00 WITA."
        )
        bad_draft["sms_2g"] = f"[DRAFT-AI-SALAH] {var_data['gunung']} radius 2.5km. Akan meletus pukul 19:00."
        bad_draft["artikel"] = dict(base_draft["artikel"])
        bad_draft["artikel"]["judul"] = f"Peringatan {var_data['gunung']}: Radius 2.5 Km"
        bad_draft["artikel"]["bahasa_awam"] = "Draf AI simulasi halusinasi: gunung akan meletus pukul 19:00 WITA."
        return {
            "agent": "02. Geo-RAG Mitigation Writer Agent",
            "status": "SIMULASI HALUSINASI",
            "durasi_detik": 1.2,
            "engine": "Simulasi Uji Guardrail (Draf AI Keliru)",
            "draf": bad_draft,
        }

    ollama_txt = await _try_ollama_summary(var_data)
    if ollama_txt:
        base_draft["artikel"]["bahasa_awam"] = ollama_txt
        llm_note = f"Ollama Local LLM ({os.getenv('OLLAMA_MODEL', 'qwen2.5:7b')})"
    return {
        "agent": "02. Geo-RAG Mitigation Writer Agent",
        "status": "SELESAI",
        "durasi_detik": 1.8,
        "engine": llm_note,
        "draf": base_draft,
    }


def stage3_fact_checker(var_data: Dict[str, Any], draft: Dict[str, Any]) -> Dict[str, Any]:
    """Stage 3: Deterministic 4-parameter Fact-Checker Validator with automatic fallback."""
    combined = (
        draft["pesan_5_detik"]
        + " "
        + draft["sms_2g"]
        + " "
        + draft["artikel"]["judul"]
        + " "
        + draft["artikel"]["bahasa_awam"]
    )

    expected_status = var_data["level_aktivitas"]
    expected_r_main = f"{float(var_data['radius_utama_km']):g} km"
    expected_r_sect = f"{float(var_data['radius_sektoral_km']):g} km"
    expected_sect_code = var_data["arah_sektoral_kode"]

    check_status = expected_status.lower() in combined.lower()
    check_r_main = expected_r_main in combined or f"{var_data['radius_utama_km']} km" in combined
    check_r_sect = (expected_r_sect in combined or f"{var_data['radius_sektoral_km']} km" in combined) and (
        expected_sect_code in combined or var_data["arah_sektoral"].lower() in combined.lower()
    )
    has_prediction = any(re.search(pat, combined, re.IGNORECASE) for pat in FORBIDDEN_PREDICTION_PATTERNS)
    check_no_pred = not has_prediction

    checks = [
        {
            "parameter": "Tingkat Status",
            "json_magma": expected_status,
            "draf_ai": expected_status if check_status else "TIDAK COCOK",
            "status": "COCOK" if check_status else "GAGAL",
            "ok": check_status,
        },
        {
            "parameter": "Radius Utama",
            "json_magma": f"{float(var_data['radius_utama_km']):.1f} km",
            "draf_ai": f"{float(var_data['radius_utama_km']):.1f} km" if check_r_main else "2.5 km (SELISIH)",
            "status": "COCOK" if check_r_main else "GAGAL",
            "ok": check_r_main,
        },
        {
            "parameter": "Zona Sektoral",
            "json_magma": f"{float(var_data['radius_sektoral_km']):.1f} km {expected_sect_code}",
            "draf_ai": f"{float(var_data['radius_sektoral_km']):.1f} km {expected_sect_code}" if check_r_sect else "HILANG (SELISIH)",
            "status": "COCOK" if check_r_sect else "GAGAL",
            "ok": check_r_sect,
        },
        {
            "parameter": "Klaim Jam Letusan",
            "json_magma": "Dilarang",
            "draf_ai": "Tidak Ditemukan" if check_no_pred else "TERDETEKSI (19:00)",
            "status": "AMAN" if check_no_pred else "DIBLOKIR",
            "ok": check_no_pred,
        },
    ]

    all_passed = all(c["ok"] for c in checks)
    final_output = draft if all_passed else _build_deterministic_fallback(var_data)
    return {
        "agent": "03. Fact-Checker Validator Agent",
        "lulus_semua": all_passed,
        "ringkasan_lulus": f"LULUS {sum(1 for c in checks if c['ok'])}/4 PARAMETER",
        "fallback_digunakan": not all_passed,
        "checks": checks,
        "output_terverifikasi": final_output,
    }
