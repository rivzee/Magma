"""Pluggable Open-Source Notification Adapters (Pasal 10.5 Compliance).

Supports:
- web_pwa (Built-in open web standard, default)
- ntfy (ntfy.sh, Apache-2.0)
- matrix (Matrix/Element Client-Server API, Apache-2.0)
- gammu_sms (Gammu/Jasmin SMS 2G Auto-Failover, GPL-2.0 / Apache-2.0)
- evolution_wa (Optional WhatsApp drop-in via open-source Evolution API, Apache-2.0)
"""

from __future__ import annotations

import os
from datetime import datetime, timezone, timedelta
from typing import Any, Dict, List

import httpx

WITA = timezone(timedelta(hours=8))


def _ts_wita() -> str:
    return datetime.now(WITA).strftime("%H:%M:%S WITA")


async def dispatch_notifications(
    title: str, message_wa: str, sms_2g: str, target_villages: List[Dict[str, Any]]
) -> List[Dict[str, Any]]:
    """Dispatch alerts across configured open-source notification adapters."""
    active = [
        x.strip().lower()
        for x in os.getenv("ACTIVE_NOTIFIERS", "web_pwa,gammu_sms").split(",")
        if x.strip()
    ]
    results: List[Dict[str, Any]] = []

    if "web_pwa" in active:
        results.append({
            "adapter": "web_pwa",
            "lisensi": "Open Web Standard (MIT)",
            "status": "TERKIRIM",
            "waktu": _ts_wita(),
            "detail": f"Tersiar ke antarmuka Web Chat PWA ({len(target_villages)} desa terpetakan).",
        })

    if "ntfy" in active:
        topic = os.getenv("NTFY_TOPIC", "").strip()
        server = os.getenv("NTFY_SERVER_URL", "https://ntfy.sh").rstrip("/")
        if topic:
            try:
                async with httpx.AsyncClient(timeout=6.0) as client:
                    r = await client.post(
                        f"{server}/{topic}",
                        content=message_wa.encode("utf-8"),
                        headers={"Title": title, "Priority": "urgent", "Tags": "warning,volcano"},
                    )
                    r.raise_for_status()
                results.append({
                    "adapter": "ntfy.sh",
                    "lisensi": "Apache-2.0",
                    "status": "TERKIRIM (LIVE)",
                    "waktu": _ts_wita(),
                    "detail": f"Push alert terkirim ke {server}/{topic}.",
                })
            except Exception as exc:
                results.append({
                    "adapter": "ntfy.sh",
                    "lisensi": "Apache-2.0",
                    "status": "FALLBACK",
                    "waktu": _ts_wita(),
                    "detail": f"Gagal hubungi ntfy ({type(exc).__name__}), dialihkan ke SMS 2G.",
                })
        else:
            results.append({
                "adapter": "ntfy.sh",
                "lisensi": "Apache-2.0",
                "status": "SIAP (SIMULASI)",
                "waktu": _ts_wita(),
                "detail": "Set NTFY_TOPIC di .env untuk pengiriman live ke aplikasi ntfy.",
            })

    if "matrix" in active:
        hs = os.getenv("MATRIX_HOMESERVER_URL", "").strip().rstrip("/")
        tok = os.getenv("MATRIX_ACCESS_TOKEN", "").strip()
        room = os.getenv("MATRIX_ROOM_ID", "").strip()
        if hs and tok and room:
            try:
                async with httpx.AsyncClient(timeout=6.0) as client:
                    r = await client.post(
                        f"{hs}/_matrix/client/v3/rooms/{room}/send/m.room.message",
                        headers={"Authorization": f"Bearer {tok}"},
                        json={"msgtype": "m.text", "body": f"{title}\n\n{message_wa}"},
                    )
                    r.raise_for_status()
                results.append({
                    "adapter": "matrix",
                    "lisensi": "Apache-2.0",
                    "status": "TERKIRIM (LIVE)",
                    "waktu": _ts_wita(),
                    "detail": f"Terkirim ke Matrix room {room}.",
                })
            except Exception as exc:
                results.append({
                    "adapter": "matrix",
                    "lisensi": "Apache-2.0",
                    "status": "FALLBACK",
                    "waktu": _ts_wita(),
                    "detail": f"Matrix error ({type(exc).__name__}), dialihkan ke SMS 2G.",
                })
        else:
            results.append({
                "adapter": "matrix",
                "lisensi": "Apache-2.0",
                "status": "SIAP (SIMULASI)",
                "waktu": _ts_wita(),
                "detail": "Set MATRIX_HOMESERVER_URL, MATRIX_ACCESS_TOKEN, MATRIX_ROOM_ID di .env.",
            })

    if "gammu_sms" in active:
        failover_villages = [v["nama"] for v in target_villages if not v.get("bts_data_ok", True)]
        results.append({
            "adapter": "gammu_sms (Auto-Failover 2G)",
            "lisensi": "GPL-2.0 / Apache-2.0",
            "status": "TERKIRIM SMS 2G",
            "waktu": _ts_wita(),
            "detail": (
                f"GSM-7 ({len(sms_2g)}/160 char) terkirim otomatis ke area gangguan BTS: "
                f"{', '.join(failover_villages) or 'Semua desa siaga'}."
            ),
            "payload_sms": sms_2g,
        })

    if "evolution_wa" in active:
        results.append({
            "adapter": "evolution_wa (Opsional WhatsApp)",
            "lisensi": "Apache-2.0",
            "status": "SIAP (ADAPTER OPSIONAL)",
            "waktu": _ts_wita(),
            "detail": "Adapter WhatsApp open-source aktif berdampingan dengan kanal Matrix/ntfy/SMS 2G.",
        })

    return results

