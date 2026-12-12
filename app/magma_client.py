"""Backend proxy & cache client for MAGMA Indonesia API (PVMBG).

Supports multi-volcano monitoring (G. Lewotobi Laki-laki, G. Merapi, G. Semeru, G. Bromo)
with strict backend-only credentials, token reuse (<= 1 login/hour), and TTL caching (>= 10s).
"""

from __future__ import annotations

import os
import time
from datetime import datetime, timezone, timedelta
from typing import Any, Dict, List, Optional, Tuple

import httpx

WITA = timezone(timedelta(hours=8))

OFFICIAL_SOURCE_LABEL = "MAGMA Indonesia, PVMBG"
OFFICIAL_DISCLAIMER = (
    "Aplikasi ini bersifat independen dan bukan merupakan kanal peringatan resmi PVMBG. "
    "Sistem tidak memprediksi jam letusan."
)


def _now_wita_str() -> str:
    return datetime.now(WITA).strftime("%Y-%m-%d %H:%M WITA")


DEMO_VOLCANOES: Dict[str, Dict[str, Any]] = {
    "lewotobi": {
        "id": "lewotobi",
        "is_simulation": True,
        "simulation_banner": "Mode Simulasi",
        "gunung": "G. Lewotobi Laki-laki",
        "lokasi": "Flores Timur, NTT",
        "koordinat": {"lat": -8.5389, "lon": 122.7750},
        "level_kode": 3,
        "level_aktivitas": "Level III (Siaga)",
        "kode_vona": "ORANGE",
        "kolom_abu": "800 m Kelabu ke Barat Daya",
        "kegempaan": {
            "vulkanik_dalam": 8,
            "guguran": 14,
            "tremor_amplitudo_mm": 4.0,
            "ringkasan": "14x Guguran, 8x Vulkanik Dalam, Tremor 4.0 mm",
        },
        "radius_utama_km": 5.0,
        "radius_sektoral_km": 6.0,
        "arah_sektoral": "Barat Daya - Timur Laut",
        "arah_sektoral_kode": "BD-TL",
        "sektor_sudut": [(195, 255), (15, 75)],
        "posko_utama": "Posko SDK Kemiri, Desa Boru (7.2 km, di luar area bahaya). Siaga 24 Jam: Pusdalops BPBD Flores Timur & Pos PGA Lewotobi.",
        "waktu_rilis": "2026-12-12 14:20 WITA",
        "desa": [
            {"id": "dulipali", "nama": "Desa Dulipali", "kecamatan": "Ile Bura", "lat": -8.5260, "lon": 122.7395, "arah": "Barat", "bts_data_ok": True},
            {"id": "klatanlo", "nama": "Desa Klatanlo", "kecamatan": "Wulanggitang", "lat": -8.5688, "lon": 122.7465, "arah": "Barat Daya", "bts_data_ok": False},
            {"id": "hokeng", "nama": "Desa Hokeng Jaya", "kecamatan": "Wulanggitang", "lat": -8.5735, "lon": 122.7540, "arah": "Barat Daya", "bts_data_ok": False},
            {"id": "nawokote", "nama": "Desa Nawokote", "kecamatan": "Wulanggitang", "lat": -8.5780, "lon": 122.7380, "arah": "Barat Daya", "bts_data_ok": True},
            {"id": "boru", "nama": "Desa Boru (Posko SDK Kemiri)", "kecamatan": "Wulanggitang", "lat": -8.5280, "lon": 122.7105, "arah": "Barat", "bts_data_ok": True, "is_posko": True},
            {"id": "pululera", "nama": "Desa Pululera", "kecamatan": "Wulanggitang", "lat": -8.5010, "lon": 122.8165, "arah": "Timur Laut", "bts_data_ok": True},
        ],
    },
    "merapi": {
        "id": "merapi",
        "is_simulation": True,
        "simulation_banner": "Mode Simulasi",
        "gunung": "G. Merapi",
        "lokasi": "DI Yogyakarta & Jawa Tengah",
        "koordinat": {"lat": -7.5407, "lon": 110.4457},
        "level_kode": 3,
        "level_aktivitas": "Level III (Siaga)",
        "kode_vona": "ORANGE",
        "kolom_abu": "600 m Putih-Kelabu ke Barat Daya",
        "kegempaan": {
            "vulkanik_dalam": 5,
            "guguran": 29,
            "tremor_amplitudo_mm": 3.2,
            "ringkasan": "29x Guguran, 5x Vulkanik Dalam, Tremor 3.2 mm",
        },
        "radius_utama_km": 5.0,
        "radius_sektoral_km": 7.0,
        "arah_sektoral": "Selatan - Barat Daya",
        "arah_sektoral_kode": "S-BD",
        "sektor_sudut": [(175, 245)],
        "posko_utama": "Barak Pengungsian Glagaharjo & Pakem, Sleman (8.5 km di luar area bahaya). Siaga 24 Jam: BPPTKG Yogyakarta & BPBD Sleman.",
        "waktu_rilis": "2026-12-12 13:45 WIB",
        "desa": [
            {"id": "glagaharjo", "nama": "Desa Glagaharjo", "kecamatan": "Cangkringan", "lat": -7.6020, "lon": 110.4560, "arah": "Selatan", "bts_data_ok": True, "is_posko": True},
            {"id": "kalitengah", "nama": "Dusun Kalitengah Lor", "kecamatan": "Cangkringan", "lat": -7.5840, "lon": 110.4520, "arah": "Selatan", "bts_data_ok": False},
            {"id": "turgo", "nama": "Dusun Turgo", "kecamatan": "Pakem", "lat": -7.5865, "lon": 110.4220, "arah": "Barat Daya", "bts_data_ok": True},
            {"id": "tlogolele", "nama": "Desa Tlogolele", "kecamatan": "Selo", "lat": -7.5230, "lon": 110.4090, "arah": "Barat Laut", "bts_data_ok": True},
        ],
    },
    "semeru": {
        "id": "semeru",
        "is_simulation": True,
        "simulation_banner": "Mode Simulasi",
        "gunung": "G. Semeru",
        "lokasi": "Lumajang & Malang, Jawa Timur",
        "koordinat": {"lat": -8.1077, "lon": 112.9224},
        "level_kode": 2,
        "level_aktivitas": "Level II (Waspada)",
        "kode_vona": "ORANGE",
        "kolom_abu": "500 m Putih-Kelabu ke Tenggara",
        "kegempaan": {
            "vulkanik_dalam": 3,
            "guguran": 18,
            "tremor_amplitudo_mm": 2.4,
            "ringkasan": "18x Guguran, 3x Vulkanik Dalam, Tremor 2.4 mm",
        },
        "radius_utama_km": 3.0,
        "radius_sektoral_km": 8.0,
        "arah_sektoral": "Tenggara (Besuk Kobokan)",
        "arah_sektoral_kode": "TG",
        "sektor_sudut": [(110, 160)],
        "posko_utama": "Posko Pengungsian Candipuro, Lumajang (10.5 km di luar jalur lahar). Siaga 24 Jam: Pos PGA Semeru & BPBD Lumajang.",
        "waktu_rilis": "2026-12-12 12:30 WIB",
        "desa": [
            {"id": "supiturang", "nama": "Desa Supiturang", "kecamatan": "Pronojiwo", "lat": -8.1650, "lon": 112.9760, "arah": "Tenggara", "bts_data_ok": False},
            {"id": "sumberwuluh", "nama": "Desa Sumberwuluh", "kecamatan": "Candipuro", "lat": -8.1790, "lon": 113.0010, "arah": "Tenggara", "bts_data_ok": True},
            {"id": "candipuro", "nama": "Posko Candipuro", "kecamatan": "Candipuro", "lat": -8.1480, "lon": 113.0120, "arah": "Timur", "bts_data_ok": True, "is_posko": True},
        ],
    },
    "bromo": {
        "id": "bromo",
        "is_simulation": True,
        "simulation_banner": "Mode Simulasi",
        "gunung": "G. Bromo",
        "lokasi": "Probolinggo & Pasuruan, Jawa Timur",
        "koordinat": {"lat": -7.9425, "lon": 112.9530},
        "level_kode": 2,
        "level_aktivitas": "Level II (Waspada)",
        "kode_vona": "YELLOW",
        "kolom_abu": "250 m Putih Tipis ke Barat",
        "kegempaan": {
            "vulkanik_dalam": 2,
            "guguran": 0,
            "tremor_amplitudo_mm": 1.5,
            "ringkasan": "0x Guguran, 2x Vulkanik Dalam, Tremor 1.5 mm",
        },
        "radius_utama_km": 1.0,
        "radius_sektoral_km": 2.0,
        "arah_sektoral": "Kaldera Laut Pasir",
        "arah_sektoral_kode": "KLP",
        "sektor_sudut": [(240, 310)],
        "posko_utama": "Pos Pantau Cemoro Lawang, Probolinggo (3.6 km di luar kawah aktif). Siaga 24 Jam: Pos PGA Bromo & BPBD Probolinggo.",
        "waktu_rilis": "2026-12-12 12:00 WIB",
        "desa": [
            {"id": "ngadisari", "nama": "Desa Ngadisari", "kecamatan": "Sukapura", "lat": -7.9160, "lon": 112.9630, "arah": "Utara", "bts_data_ok": True, "is_posko": True},
            {"id": "cemoro", "nama": "Cemoro Lawang", "kecamatan": "Sukapura", "lat": -7.9245, "lon": 112.9610, "arah": "Timur Laut", "bts_data_ok": True},
            {"id": "wonokitri", "nama": "Desa Wonokitri", "kecamatan": "Tosari", "lat": -7.9050, "lon": 112.9110, "arah": "Barat Laut", "bts_data_ok": True},
        ],
    },
}


class MagmaApiClient:
    """Secure backend-only MAGMA API client with token reuse & per-volcano TTL cache."""

    def __init__(self) -> None:
        self.mode = os.getenv("MAGMA_MODE", "demo").strip().lower()
        self.base_url = os.getenv("MAGMA_API_BASE_URL", "https://magma.esdm.go.id/api/v1").rstrip("/")
        self.app_id = os.getenv("MAGMA_APP_ID", "").strip()
        self.secret_key = os.getenv("MAGMA_SECRET_KEY", "").strip()
        self.cache_ttl = max(10, int(os.getenv("MAGMA_CACHE_TTL_SECONDS", "60")))
        self.min_poll_interval = max(3, int(os.getenv("MAGMA_MIN_POLL_INTERVAL_SECONDS", "10")))

        self._bearer_token: Optional[str] = None
        self._last_login_ts: float = 0.0
        self._cache: Dict[str, Tuple[float, Dict[str, Any]]] = {}

    def list_volcanoes(self) -> List[Dict[str, Any]]:
        return [
            {
                "id": vid,
                "gunung": v["gunung"],
                "lokasi": v["lokasi"],
                "level_kode": v["level_kode"],
                "level_aktivitas": v["level_aktivitas"],
            }
            for vid, v in DEMO_VOLCANOES.items()
        ]

    async def _ensure_bearer_token(self) -> Optional[str]:
        if self._bearer_token:
            return self._bearer_token
        if not self.app_id or not self.secret_key:
            return None
        now = time.time()
        if (now - self._last_login_ts) < 3600:
            return self._bearer_token
        async with httpx.AsyncClient(timeout=12.0) as client:
            resp = await client.post(
                f"{self.base_url}/auth/login",
                json={"app_id": self.app_id, "secret_key": self.secret_key},
            )
            resp.raise_for_status()
            data = resp.json()
            self._bearer_token = data.get("access_token") or data.get("token")
            self._last_login_ts = now
            return self._bearer_token

    async def get_latest_var(self, volcano_id: str = "lewotobi", force_refresh: bool = False) -> Dict[str, Any]:
        vid = volcano_id.strip().lower()
        if vid not in DEMO_VOLCANOES:
            vid = "lewotobi"
        now = time.time()

        if vid in self._cache:
            cached_ts, cached_payload = self._cache[vid]
            age = now - cached_ts
            if (not force_refresh and age < self.cache_ttl) or age < self.min_poll_interval:
                return self._wrap_attribution(cached_payload, age)

        payload: Dict[str, Any]
        if self.mode == "live" and self.app_id and self.secret_key:
            try:
                token = await self._ensure_bearer_token()
                if not token:
                    raise RuntimeError("Bearer token unavailable")
                async with httpx.AsyncClient(timeout=12.0) as client:
                    resp = await client.get(
                        f"{self.base_url}/var/latest",
                        params={"volcano": vid},
                        headers={"Authorization": f"Bearer {token}"},
                    )
                    resp.raise_for_status()
                    raw = resp.json()
                    payload = raw.get("data", raw) if isinstance(raw, dict) else dict(DEMO_VOLCANOES[vid])
                    payload["is_simulation"] = False
            except Exception:
                payload = dict(DEMO_VOLCANOES[vid])
        else:
            payload = dict(DEMO_VOLCANOES[vid])

        self._cache[vid] = (now, payload)
        return self._wrap_attribution(payload, 0.0)

    def _wrap_attribution(self, payload: Dict[str, Any], cache_age_sec: float) -> Dict[str, Any]:
        is_stale = cache_age_sec > (self.cache_ttl * 3)
        enriched = dict(payload)
        enriched["atribusi"] = {
            "sumber": OFFICIAL_SOURCE_LABEL,
            "waktu_diperbarui": _now_wita_str(),
            "usia_cache_detik": round(cache_age_sec, 1),
            "cache_kedaluwarsa": is_stale,
            "disclaimer": OFFICIAL_DISCLAIMER,
        }
        return enriched
