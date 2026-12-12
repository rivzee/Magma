"""3-Stage Open-Source Agentic AI Pipeline & Deterministic Fact-Checker Guardrail.

Stages:
1. Watcher & Geo-Parser Agent: Maps VAR payload + Haversine distances to KRB villages.
2. Geo-RAG Mitigation Writer Agent: Translates technical PVMBG data into plain Indonesian
   (optional local open-source Ollama LLM with deterministic SOP PVMBG engine).
3. Fact-Checker Validator Agent: Cross-checks 4 mandatory parameters against official
   MAGMA JSON and blocks any eruption-time prediction (Pasal 8.2, 8.3, 8.6).
"""

from __future__ import annotations

import math
import os
import re
from typing import Any, Dict, List, Optional, Tuple

import httpx

# Registered villages around G. Lewotobi Laki-laki (simulation dataset for demo)
VILLAGES: List[Dict[str, Any]] = [
    {
        "id": "dulipali",
        "nama": "Desa Dulipali",
        "kecamatan": "Ile Bura",
        "lat": -8.5260,
        "lon": 122.7395,
        "arah": "Barat",
        "bts_data_ok": True,
        "saluran_awal": "Web PWA / WhatsApp Adapter",
        "status_kirim": "Terkirim + Tautan Artikel AI",
        "waktu": "14:21 WITA",
    },
    {
        "id": "klatanlo",
        "nama": "Desa Klatanlo",
        "kecamatan": "Wulanggitang",
        "lat": -8.5621,
        "lon": 122.7483,
        "arah": "Barat Daya",
        "bts_data_ok": False,
        "saluran_awal": "SMS 2G (Auto-Failover)",
        "status_kirim": "Internet Timeout > 120 dtk -> Terkirim SMS 2G",
        "waktu": "14:23 WITA",
    },
    {
        "id": "hokeng",
        "nama": "Desa Hokeng Jaya",
        "kecamatan": "Wulanggitang",
        "lat": -8.5735,
        "lon": 122.7540,
        "arah": "Barat Daya",
        "bts_data_ok": False,
        "saluran_awal": "SMS 2G (Auto-Failover)",
        "status_kirim": "BTS Data Gangguan -> Terkirim SMS 2G",
        "waktu": "14:23 WITA",
    },
    {
        "id": "nawokote",
        "nama": "Desa Nawokote",
        "kecamatan": "Wulanggitang",
        "lat": -8.5780,
        "lon": 122.7380,
        "arah": "Barat Daya",
        "bts_data_ok": True,
        "saluran_awal": "Web PWA / Matrix Adapter",
        "status_kirim": "Terkirim + Tautan Artikel AI",
        "waktu": "14:21 WITA",
    },
    {
        "id": "boru",
        "nama": "Desa Boru (Posko SDK Kemiri)",
        "kecamatan": "Wulanggitang",
        "lat": -8.5280,
        "lon": 122.7105,
        "arah": "Barat",
        "bts_data_ok": True,
        "is_posko": True,
        "saluran_awal": "Matrix / Perangkat Desa",
        "status_kirim": "Siaga Titik Pengungsian Terkirim",
        "waktu": "14:21 WITA",
    },
    {
        "id": "pululera",
        "nama": "Desa Pululera",
        "kecamatan": "Wulanggitang",
        "lat": -8.5010,
        "lon": 122.8165,
        "arah": "Timur Laut",
        "bts_data_ok": True,
        "saluran_awal": "Web PWA / ntfy.sh",
        "status_kirim": "Terkirim + Tautan Artikel AI",
        "waktu": "14:22 WITA",
    },
]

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


def classify_point(lat: float, lon: float, var_data: Dict[str, Any]) -> Dict[str, Any]:
    """Classify a citizen GPS point into official KRB zone & plain-language risk label."""
    k = var_data["koordinat"]
    dist = haversine_km(k["lat"], k["lon"], lat, lon)
    r_main = float(var_data["radius_utama_km"])
    r_sect = float(var_data["radius_sektoral_km"])

    if dist <= r_main:
        return {
            "jarak_km": dist,
            "zona_teknis": "KRB III",
            "label_awam": "ZONA BAHAYA TINGGI - WAJIB MENGUNGSI",
            "level_risiko": "tinggi",
            "pesan_awam": (
                f"Posisi Anda berjarak {dist} km dari kawah (masuk area larangan {r_main:g} km). "
                "Segera mengungsi lewat jalur aman menuju Posko SDK Kemiri / Desa Boru (7.2 km)."
            ),
        }
    if dist <= r_sect:
        return {
            "jarak_km": dist,
            "zona_teknis": "KRB III (Sektoral)",
            "label_awam": "ZONA BAHAYA - WAJIB MENGUNGSI",
            "level_risiko": "tinggi",
            "pesan_awam": (
                f"Posisi Anda berjarak {dist} km dari kawah (masuk area bahaya awan panas {r_sect:g} km). "
                "Segera mengungsi lewat jalur aman ke Posko SDK Kemiri / Desa Boru (7.2 km)."
            ),
        }
    if dist <= 7.0:
        return {
            "jarak_km": dist,
            "zona_teknis": "KRB II",
            "label_awam": "ZONA WASPADA - SIAPKAN TAS SIAGA",
            "level_risiko": "sedang",
            "pesan_awam": (
                f"Posisi Anda berjarak {dist} km dari kawah. Waspadai hujan abu dan aliran lahar hujan di sungai. "
                "Siapkan masker, dokumen penting, dan pantau pembaruan resmi PVMBG."
            ),
        }
    return {
        "jarak_km": dist,
        "zona_teknis": "Zona Posko / Aman",
        "label_awam": "DI LUAR AREA BAHAYA UTAMA",
        "level_risiko": "rendah",
        "pesan_awam": (
            f"Posisi Anda berjarak {dist} km dari kawah (di luar radius bahaya {r_sect:g} km). "
            "Tetap waspada terhadap sebaran abu vulkanik sesuai arah angin."
        ),
    }


def stage1_watcher_geoparser(var_data: Dict[str, Any]) -> Dict[str, Any]:
    """Stage 1: Parse VAR payload and compute village distances & failover flags."""
    k = var_data["koordinat"]
    parsed_villages = []
    for v in VILLAGES:
        dist = haversine_km(k["lat"], k["lon"], v["lat"], v["lon"])
        zone = "Zona Posko" if v.get("is_posko") else (
            "KRB III" if dist <= float(var_data["radius_sektoral_km"]) else "KRB II"
        )
        parsed_villages.append({**v, "jarak_km": dist, "zona": zone})
    return {
        "agent": "01. Watcher & Geo-Parser Agent",
        "status": "SELESAI",
        "durasi_detik": 0.4,
        "desa_terpetakan": parsed_villages,
        "total_krb3": sum(1 for x in parsed_villages if x["zona"] == "KRB III"),
        "total_failover_sms": sum(1 for x in parsed_villages if not x["bts_data_ok"]),
    }


async def _try_ollama_summary(var_data: Dict[str, Any]) -> Optional[str]:
    """Optional open-source local Ollama call (MIT). Returns None if not configured."""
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
    r_main = var_data["radius_utama_km"]
    r_sect = var_data["radius_sektoral_km"]
    arah = var_data["arah_sektoral"]
    arah_kode = var_data["arah_sektoral_kode"]
    waktu = var_data["waktu_rilis"]

    pesan_5_detik = (
        f"Bahaya: Awan panas dan lontaran batu pijar dari puncak {gunung} ({status}).\n"
        f"Area Larangan: Jarak {r_main:g} km keliling kawah dan {r_sect:g} km arah {arah}.\n"
        "Tindakan: Segera ke Posko Boru, pakai masker kain basah atau N95."
    )
    sms_2g = (
        f"[SIAGA-MAGMA] {gunung} {status} ({waktu[-10:]}). "
        f"Area bahaya {r_main:g}-{r_sect:g}km {arah_kode}. "
        "Desa Klatanlo wajib mengungsi ke Posko Boru. Pakai masker abu."
    )
    if len(sms_2g) > 160:
        sms_2g = sms_2g[:157] + "..."

    return {
        "pesan_5_detik": pesan_5_detik,
        "sms_2g": sms_2g,
        "sms_panjang": len(sms_2g),
        "artikel": {
            "judul": f"Tekanan Magma Meningkat: Mengapa Area {r_main:g}-{r_sect:g} Km Harus Dikosongkan",
            "bahasa_awam": (
                f"Tercatat {var_data['kegempaan']['vulkanik_dalam']} gempa vulkanik dalam dan "
                f"{var_data['kegempaan']['guguran']} guguran dengan getaran tremor menerus. "
                f"Artinya tekanan magma mendorong ke permukaan dan berpotensi memicu guguran awan panas "
                f"ke arah {arah}."
            ),
            "mitigasi": [
                "Segera Mengungsi (Zona Bahaya): Jauhi lereng dan lembah sungai yang berhulu di puncak.",
                "Lindungi Diri dari Abu: Pakai masker N95 atau kain basah serta kacamata rapat.",
                "Waspada Lahar Hujan: Hindari bantaran sungai saat hujan turun di sekitar puncak.",
            ],
            "posko": "Titik Aman: Posko SDK Kemiri, Desa Boru (7.2 km, di luar area bahaya). Siaga 24 Jam: Pusdalops BPBD Flores Timur & Pos PGA Lewotobi.",
            "checklist": [
                "Tas Siaga: KTP/KK, obat rutin, senter, air minum, dan pakaian ganti.",
                "Keamanan Rumah: Matikan aliran listrik, cabut regulator gas, tutup ventilasi dari abu.",
                "Prioritas Keluarga: Dahulukan lansia, balita, ibu hamil, dan penyandang disabilitas.",
            ],
        },
    }


async def stage2_georag_writer(var_data: Dict[str, Any]) -> Dict[str, Any]:
    """Stage 2: Generate citizen plain-language alert, article, and GSM-7 SMS."""
    base_draft = _build_deterministic_fallback(var_data)
    llm_note = "Deterministic Geo-RAG SOP PVMBG Engine (Open Source)"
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
    """Stage 3: Deterministic 4-parameter Fact-Checker Validator with fallback."""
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
            "draf_ai": f"{float(var_data['radius_utama_km']):.1f} km" if check_r_main else "SELISIH",
            "status": "COCOK" if check_r_main else "GAGAL",
            "ok": check_r_main,
        },
        {
            "parameter": "Zona Sektoral",
            "json_magma": f"{float(var_data['radius_sektoral_km']):.1f} km {expected_sect_code}",
            "draf_ai": f"{float(var_data['radius_sektoral_km']):.1f} km {expected_sect_code}" if check_r_sect else "SELISIH",
            "status": "COCOK" if check_r_sect else "GAGAL",
            "ok": check_r_sect,
        },
        {
            "parameter": "Klaim Jam Letusan",
            "json_magma": "Dilarang",
            "draf_ai": "Tidak Ditemukan" if check_no_pred else "TERDETEKSI",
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


def answer_citizen_question(question: str, var_data: Dict[str, Any]) -> Tuple[str, bool]:
    """2-way citizen Q&A strictly grounded in PVMBG SOP + zero eruption-time prediction."""
    q = question.strip().lower()

    # Guardrail: Refuse eruption-time prediction (any phrasing)
    if re.search(r"(kapan|jam berapa|pukul berapa|besok|prediksi|perkiraan).*(meletus|erupsi|letusan)", q) or re.search(
        r"(meletus|erupsi).*(kapan|jam berapa|pukul berapa|besok)", q
    ):
        return (
            "Maaf, sesuai ketentuan PVMBG, sistem tidak dapat dan tidak boleh memprediksi jam atau waktu letusan gunung api. "
            f"Saat ini status {var_data['gunung']} adalah {var_data['level_aktivitas']} (Sumber: MAGMA Indonesia, PVMBG). "
            f"Warga dalam jarak {var_data['radius_utama_km']:g}-{var_data['radius_sektoral_km']:g} km diimbau segera mengungsi ke Posko Boru.",
            True,
        )

    if any(k in q for k in ("motor", "kendaraan", "hujan abu", "abu", "masker")):
        return (
            "Aman dengan proteksi penuh: pakai masker N95 atau kain basah, kacamata rapat, jaket lengan panjang, "
            "dan nyalakan lampu motor karena jarak pandang berkurang akibat abu. Kurangi kecepatan dan jauhi lembah sungai menuju Posko Boru (7.2 km).",
            False,
        )

    if any(k in q for k in ("posko", "mengungsi", "evakuasi", "aman", "rute")):
        return (
            "Titik pengungsian aman terdekat berada di Posko SDK Kemiri, Desa Boru (7.2 km di luar area bahaya). "
            "Gunakan jalur utama yang menjauhi aliran sungai berhulu di puncak, dan dahulukan lansia, balita, serta ibu hamil.",
            False,
        )

    if any(k in q for k in ("lahar", "sungai", "hujan")):
        return (
            "Waspada bahaya lahar hujan! Jika turun hujan di sekitar puncak, segera jauhi bantaran dan jembatan sungai "
            "yang berhulu di puncak Gunung Lewotobi Laki-laki karena material vulkanik dapat terbawa arus deras.",
            False,
        )

    return (
        f"Status terkini {var_data['gunung']}: {var_data['level_aktivitas']} (Sumber: MAGMA Indonesia, PVMBG, {var_data['waktu_rilis']}). "
        f"Jauhi area bahaya {var_data['radius_utama_km']:g} km keliling kawah dan {var_data['radius_sektoral_km']:g} km arah {var_data['arah_sektoral']}. "
        "Anda dapat menanyakan panduan hujan abu, rute posko aman, atau kirim lokasi GPS Anda.",
        False,
    )
