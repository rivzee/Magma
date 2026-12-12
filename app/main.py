"""SIAGA MAGMA - Lean Open-Source FastAPI Backend.

Core flow:
  MAGMA API (cached backend proxy) -> 3-Stage Agentic AI + Fact-Checker 4/4
  -> OpenStreetMap PNG Hazard Poster + Mitigation Article -> Broadcast Channel & SMS preview.

Complies with MAGMA API Hackathon 2026:
- Pasal 2.5 & 2.6: Backend-only MAGMA API proxy & credential isolation.
- Pasal 3.2 & 3.4: Cached polling (>= 3s) & max 1 login/hour.
- Pasal 7.1: Authenticated publish endpoint (X-Operator-Token) & security headers.
- Pasal 8.1 & 8.5: Mandatory PVMBG attribution, timestamps, and non-official disclaimer.
- Pasal 10: 100% open-source runtime & pluggable open-source notification adapters.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Dict, List, Optional

from dotenv import load_dotenv
from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles

from app.agentic_pipeline import (
    stage1_watcher_geoparser,
    stage2_georag_writer,
    stage3_fact_checker,
)
from app.magma_client import MagmaApiClient, OFFICIAL_DISCLAIMER, OFFICIAL_SOURCE_LABEL
from app.notifiers import dispatch_notifications
from app.poster_generator import generate_hazard_poster_png

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"

app = FastAPI(
    title="SIAGA MAGMA Open-Source API",
    version="1.0.0",
    description=(
        "Aplikasi independen konversi data gunung api menjadi artikel mitigasi & saluran siaga. "
        "Sumber data: MAGMA Indonesia, PVMBG. Bukan merupakan kanal peringatan resmi PVMBG."
    ),
)

magma_client = MagmaApiClient()
OPERATOR_TOKEN = os.getenv("OPERATOR_ADMIN_TOKEN", "siaga-demo-operator-2026").strip()
BROADCAST_HISTORY: List[Dict[str, Any]] = []


@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    return response


def _verify_operator(x_operator_token: Optional[str]) -> None:
    if not x_operator_token or x_operator_token.strip() != OPERATOR_TOKEN:
        raise HTTPException(
            status_code=401,
            detail="Akses ditolak: aksi penerbitan memerlukan X-Operator-Token yang valid (Pasal 7.1).",
        )


@app.get("/api/health")
async def health() -> Dict[str, Any]:
    return {
        "status": "ok",
        "mode": magma_client.mode,
        "sumber": OFFICIAL_SOURCE_LABEL,
        "disclaimer": OFFICIAL_DISCLAIMER,
    }


@app.get("/api/poster.png")
async def get_poster_png():
    """Auto-generated OpenStreetMap + BPPTKG hazard poster PNG for broadcast channel."""
    var_data = await magma_client.get_latest_var()
    s1 = stage1_watcher_geoparser(var_data)
    png = await generate_hazard_poster_png(var_data, s1["desa_terpetakan"])
    return Response(content=png, media_type="image/png")


@app.get("/api/dashboard")
async def get_dashboard_state() -> Dict[str, Any]:
    """Return cached MAGMA VAR payload + 3-stage Agentic Guardrail output."""
    var_data = await magma_client.get_latest_var()
    s1 = stage1_watcher_geoparser(var_data)
    s2 = await stage2_georag_writer(var_data)
    s3 = stage3_fact_checker(var_data, s2["draf"])
    return {
        "var": var_data,
        "stage1_watcher": s1,
        "stage2_writer": s2,
        "stage3_fact_checker": s3,
        "riwayat_siaran": BROADCAST_HISTORY[-5:],
    }


@app.post("/api/operator/broadcast")
async def operator_broadcast(
    x_operator_token: Optional[str] = Header(default=None),
) -> Dict[str, Any]:
    """Authenticated publish trigger for verified AI article & channel alert."""
    _verify_operator(x_operator_token)
    var_data = await magma_client.get_latest_var()
    s1 = stage1_watcher_geoparser(var_data)
    s2 = await stage2_georag_writer(var_data)
    s3 = stage3_fact_checker(var_data, s2["draf"])
    verified = s3["output_terverifikasi"]

    dispatches = await dispatch_notifications(
        title=f"{var_data['level_aktivitas']} - {var_data['gunung']}",
        message_wa=verified["pesan_5_detik"],
        sms_2g=verified["sms_2g"],
        target_villages=s1["desa_terpetakan"],
    )
    record = {
        "gunung": var_data["gunung"],
        "status": var_data["level_aktivitas"],
        "lulus_guardrail": s3["lulus_semua"],
        "hasil_adapter": dispatches,
    }
    BROADCAST_HISTORY.append(record)
    return {"ok": True, "siaran": record, "atribusi": var_data["atribusi"]}


if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


@app.get("/")
async def index():
    idx = STATIC_DIR / "index.html"
    if not idx.exists():
        return JSONResponse({"message": "SIAGA MAGMA API aktif. Buka /docs untuk Swagger UI."})
    return FileResponse(str(idx))
