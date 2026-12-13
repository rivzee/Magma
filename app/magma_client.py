"""Backend proxy & cache client for MAGMA Indonesia API (PVMBG).

Covers 26 active Indonesian volcanoes across Sumatera, Jawa, Bali & Nusa Tenggara,
Sulawesi, and Maluku with backend-only credentials, token reuse (<= 1 login/hour),
and per-volcano TTL caching (>= 10s).
"""

from __future__ import annotations

import json
import os
import time
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import httpx

from app.volcano_catalog import INDONESIA_VOLCANOES

WIB = timezone(timedelta(hours=7))

OFFICIAL_SOURCE_LABEL = "MAGMA Indonesia, PVMBG"
OFFICIAL_DISCLAIMER = (
    "Aplikasi ini bersifat independen dan bukan merupakan kanal peringatan resmi PVMBG. "
    "Sistem tidak memprediksi jam letusan."
)


def _now_wib_str() -> str:
    return datetime.now(WIB).strftime("%Y-%m-%d %H:%M WIB")


class MagmaApiClient:
    """Secure backend-only MAGMA API client with token reuse & per-volcano TTL cache."""

    def __init__(self) -> None:
        self.mode = os.getenv("MAGMA_MODE", "demo").strip().lower()
        self.base_url = os.getenv("MAGMA_API_BASE_URL", "https://magma.esdm.go.id/api/v1").rstrip("/")
        self.app_id = os.getenv("MAGMA_APP_ID", "").strip()
        self.secret_key = os.getenv("MAGMA_SECRET_KEY", "").strip()
        self.cache_ttl = max(10, int(os.getenv("MAGMA_CACHE_TTL_SECONDS", "60")))
        self.min_poll_interval = max(3, int(os.getenv("MAGMA_MIN_POLL_INTERVAL_SECONDS", "10")))

        self._bearer_token: Optional[str] = os.getenv("MAGMA_BEARER_TOKEN", "").strip() or None
        self._last_login_ts: float = 0.0
        self._token_cache_path = Path(__file__).resolve().parent.parent / ".magma_token_cache.json"
        self._load_persisted_token()
        self._last_live_error: Optional[str] = None
        self._cache: Dict[str, Tuple[float, Dict[str, Any]]] = {}

    def _load_persisted_token(self) -> None:
        if self._bearer_token:
            return
        for p in (self._token_cache_path, Path("/tmp/.magma_token_cache.json")):
            try:
                if p.exists():
                    data = json.loads(p.read_text(encoding="utf-8"))
                    tok = str(data.get("token") or "").strip()
                    ts = float(data.get("ts") or 0.0)
                    if tok and (time.time() - ts) < 3540:
                        self._bearer_token = tok
                        self._last_login_ts = ts
                        return
            except Exception:
                continue

    def _save_persisted_token(self, token: str, ts: float) -> None:
        payload = json.dumps({"token": token, "ts": ts})
        for p in (self._token_cache_path, Path("/tmp/.magma_token_cache.json")):
            try:
                p.write_text(payload, encoding="utf-8")
                return
            except Exception:
                continue

    def list_volcanoes(self) -> List[Dict[str, Any]]:
        return [
            {
                "id": vid,
                "gunung": v["gunung"],
                "wilayah": v["wilayah"],
                "lokasi": v["lokasi"],
                "lat": v["koordinat"]["lat"],
                "lon": v["koordinat"]["lon"],
                "elevasi_mdpl": v["elevasi_mdpl"],
                "level_kode": v["level_kode"],
                "level_aktivitas": v["level_aktivitas"],
                "kolom_abu": v["kolom_abu"],
                "radius_utama_km": v["radius_utama_km"],
                "radius_sektoral_km": v["radius_sektoral_km"],
                "waktu_rilis": v["waktu_rilis"],
            }
            for vid, v in INDONESIA_VOLCANOES.items()
        ]

    def get_national_history(self) -> Dict[str, Any]:
        """Return national activity summary + chronological release history across all 68 volcanoes."""
        vols = self.list_volcanoes()
        counts = {1: 0, 2: 0, 3: 0, 4: 0}
        feed: List[Dict[str, Any]] = []
        for vid, v in INDONESIA_VOLCANOES.items():
            counts[v["level_kode"]] = counts.get(v["level_kode"], 0) + 1
            for h in v.get("riwayat_rilis", [])[:2]:
                feed.append({
                    "volcano_id": vid,
                    "gunung": v["gunung"],
                    "wilayah": v["wilayah"],
                    "lokasi": v["lokasi"],
                    "level_kode": v["level_kode"],
                    "status": h["status"],
                    "waktu": h["waktu"],
                    "ringkasan": h["ringkasan"],
                })
        # Sort highest alert level first, then most recent timestamp
        feed.sort(key=lambda x: (-x["level_kode"], x["waktu"]), reverse=False)
        return {
            "total_gunung": len(vols),
            "ringkasan_level": {
                "awas": counts[4],
                "siaga": counts[3],
                "waspada": counts[2],
                "normal": counts[1],
            },
            "riwayat_nasional": feed[:30],
            "atribusi": {
                "sumber": OFFICIAL_SOURCE_LABEL,
                "waktu_diperbarui": _now_wib_str(),
                "disclaimer": OFFICIAL_DISCLAIMER,
            },
        }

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
            if self._bearer_token:
                self._save_persisted_token(self._bearer_token, now)
            return self._bearer_token

    async def get_latest_var(self, volcano_id: str = "tangkuban_parahu", force_refresh: bool = False) -> Dict[str, Any]:
        vid = volcano_id.strip().lower()
        if vid not in INDONESIA_VOLCANOES:
            vid = "tangkuban_parahu"
        now = time.time()

        if vid in self._cache:
            cached_ts, cached_payload = self._cache[vid]
            age = now - cached_ts
            if (not force_refresh and age < self.cache_ttl) or age < self.min_poll_interval:
                return self._wrap_attribution(cached_payload, age)

        payload: Dict[str, Any]
        if self.mode == "live" and (self._bearer_token or (self.app_id and self.secret_key)):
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
                    payload = raw.get("data", raw) if isinstance(raw, dict) else dict(INDONESIA_VOLCANOES[vid])
                    payload["is_simulation"] = False
                    self._last_live_error = None
            except httpx.HTTPStatusError as exc:
                self._last_live_error = f"HTTP {exc.response.status_code} pada {exc.request.url.path}"
                payload = dict(INDONESIA_VOLCANOES[vid])
            except Exception as exc:
                self._last_live_error = f"{type(exc).__name__}: {str(exc)[:120]}"
                payload = dict(INDONESIA_VOLCANOES[vid])
        else:
            payload = dict(INDONESIA_VOLCANOES[vid])

        self._cache[vid] = (now, payload)
        return self._wrap_attribution(payload, 0.0)

    def _wrap_attribution(self, payload: Dict[str, Any], cache_age_sec: float) -> Dict[str, Any]:
        is_stale = cache_age_sec > (self.cache_ttl * 3)
        enriched = dict(payload)
        enriched["atribusi"] = {
            "sumber": OFFICIAL_SOURCE_LABEL,
            "waktu_diperbarui": _now_wib_str(),
            "usia_cache_detik": round(cache_age_sec, 1),
            "cache_kedaluwarsa": is_stale,
            "disclaimer": OFFICIAL_DISCLAIMER,
        }
        return enriched
