"""Backend proxy & cache client for MAGMA Indonesia API (PVMBG).

Complies with MAGMA API Hackathon 2026 Technical & Security Rules:
- Pasal 2.5 & 2.6: App ID, Secret Key, and Bearer Token stay strictly on backend.
- Pasal 3.2: Login requests strictly rate-limited to at most 1 per hour; token reused.
- Pasal 3.4: Mandatory response cache (polling interval >= 3s) with freshness timestamp.
- Pasal 8.1 & 8.4: Every payload includes exact attribution, timestamp, staleness flag,
  and non-official channel disclaimer.
"""

from __future__ import annotations

import os
import time
from datetime import datetime, timezone, timedelta
from typing import Any, Dict, Optional

import httpx

WITA = timezone(timedelta(hours=8))

OFFICIAL_SOURCE_LABEL = "MAGMA Indonesia, PVMBG"
OFFICIAL_DISCLAIMER = (
    "Aplikasi ini bersifat independen dan bukan merupakan kanal peringatan resmi PVMBG. "
    "Sistem tidak memprediksi jam letusan."
)


def _now_wita_str() -> str:
    return datetime.now(WITA).strftime("%Y-%m-%d %H:%M WITA")


class MagmaApiClient:
    """Secure backend-only MAGMA API client with token reuse & TTL cache."""

    def __init__(self) -> None:
        self.mode = os.getenv("MAGMA_MODE", "demo").strip().lower()
        self.base_url = os.getenv("MAGMA_API_BASE_URL", "https://magma.esdm.go.id/api/v1").rstrip("/")
        self.app_id = os.getenv("MAGMA_APP_ID", "").strip()
        self.secret_key = os.getenv("MAGMA_SECRET_KEY", "").strip()
        self.cache_ttl = max(10, int(os.getenv("MAGMA_CACHE_TTL_SECONDS", "60")))
        self.min_poll_interval = max(3, int(os.getenv("MAGMA_MIN_POLL_INTERVAL_SECONDS", "10")))

        self._bearer_token: Optional[str] = None
        self._last_login_ts: float = 0.0
        self._cached_payload: Optional[Dict[str, Any]] = None
        self._cached_at_ts: float = 0.0
        self._last_upstream_call_ts: float = 0.0

    def _demo_var_payload(self) -> Dict[str, Any]:
        """Realistic simulation VAR payload for Gunung Lewotobi Laki-laki."""
        return {
            "is_simulation": True,
            "simulation_banner": "[DATA SIMULASI DEMO - VAR PVMBG]",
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
            "rekomendasi_resmi": (
                "Masyarakat dan wisatawan tidak beraktivitas dalam radius 5.0 km dari pusat "
                "erupsi serta sektoral 6.0 km pada arah Barat Daya - Timur Laut."
            ),
            "waktu_rilis": "2026-12-12 14:20 WITA",
            "riwayat_rilis": [
                {
                    "waktu": "14:20 WITA",
                    "status": "Level III (Siaga)",
                    "ringkasan": "Area bahaya 5.0 km dan sektoral 6.0 km Barat Daya - Timur Laut.",
                },
                {
                    "waktu": "08:00 WITA",
                    "status": "Level III (Siaga)",
                    "ringkasan": "Kolom abu teramati 600 m ke arah Barat Daya.",
                },
            ],
        }

    async def _ensure_bearer_token(self) -> Optional[str]:
        """Authenticate with App ID + Secret Key (max 1 login/hour per Pasal 3.2)."""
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

    async def get_latest_var(self, force_refresh: bool = False) -> Dict[str, Any]:
        """Fetch latest VAR payload with strict cache & polling guard."""
        now = time.time()

        # Respect minimum polling interval (>= 3s per Pasal 3.4)
        if self._cached_payload is not None:
            age = now - self._cached_at_ts
            if (not force_refresh and age < self.cache_ttl) or (now - self._last_upstream_call_ts) < self.min_poll_interval:
                return self._wrap_attribution(self._cached_payload, age)

        payload: Dict[str, Any]
        if self.mode == "live" and self.app_id and self.secret_key:
            try:
                token = await self._ensure_bearer_token()
                if not token:
                    raise RuntimeError("Bearer token unavailable")
                async with httpx.AsyncClient(timeout=12.0) as client:
                    resp = await client.get(
                        f"{self.base_url}/var/latest",
                        headers={"Authorization": f"Bearer {token}"},
                    )
                    resp.raise_for_status()
                    raw = resp.json()
                    payload = raw.get("data", raw) if isinstance(raw, dict) else self._demo_var_payload()
                    payload["is_simulation"] = False
            except Exception as exc:
                # Fallback to cached payload if still fresh, otherwise demo with explicit notice
                if self._cached_payload is not None:
                    return self._wrap_attribution(
                        self._cached_payload,
                        now - self._cached_at_ts,
                        upstream_note=f"Menggunakan cache karena gangguan koneksi sementara ({type(exc).__name__}).",
                    )
                payload = self._demo_var_payload()
                payload["upstream_note"] = "Mode simulasi aktif (kredensial/endpoint live belum terhubung)."
        else:
            payload = self._demo_var_payload()

        self._cached_payload = payload
        self._cached_at_ts = now
        self._last_upstream_call_ts = now
        return self._wrap_attribution(payload, 0.0)

    def _wrap_attribution(
        self, payload: Dict[str, Any], cache_age_sec: float, upstream_note: Optional[str] = None
    ) -> Dict[str, Any]:
        is_stale = cache_age_sec > (self.cache_ttl * 3)
        enriched = dict(payload)
        enriched["atribusi"] = {
            "sumber": OFFICIAL_SOURCE_LABEL,
            "waktu_diperbarui": _now_wita_str(),
            "usia_cache_detik": round(cache_age_sec, 1),
            "cache_kedaluwarsa": is_stale,
            "disclaimer": OFFICIAL_DISCLAIMER,
        }
        if upstream_note:
            enriched["upstream_note"] = upstream_note
        return enriched

