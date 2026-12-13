"""VolcaAlert - Lean Open-Source FastAPI Backend (Deterministic, Zero-AI).

Features:
- 68 official Type-A Indonesian active volcanoes monitoring (?volcano=...)
- Backend-only MAGMA API proxy + TTL cache
- Deterministic Haversine Geo-Parser & SOP PVMBG Mitigation Engine (0% hallucination)
- Auto-generated OpenStreetMap + BPPTKG PNG hazard poster (/api/poster.png)
- Open-Source RSS 2.0 broadcast feed (/feed.xml)
- Authenticated operator publish endpoint (X-Operator-Token)
"""

from __future__ import annotations

import os
from html import escape
from pathlib import Path
from typing import Any, Dict, List, Optional

from dotenv import load_dotenv
from fastapi import FastAPI, Header, HTTPException, Query, Request
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles

from app.magma_client import MagmaApiClient, OFFICIAL_DISCLAIMER, OFFICIAL_SOURCE_LABEL
from app.mitigation_engine import (
    build_mitigation_article,
    parse_geo_hazards,
    validate_output_integrity,
)
from app.notifiers import dispatch_notifications
from app.poster_generator import generate_hazard_poster_png

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"

app = FastAPI(
    title="VolcaAlert Open-Source API",
    version="1.2.0",
    description=(
        "Aplikasi independen open source konversi data gunung api menjadi artikel mitigasi, poster peta, & saluran siaga. "
        "Sumber data: MAGMA Indonesia, PVMBG. Bukan merupakan kanal peringatan resmi PVMBG."
    ),
)

magma_client = MagmaApiClient()
OPERATOR_TOKEN = os.getenv("OPERATOR_ADMIN_TOKEN", "volcaalert-demo-operator-2026").strip()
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
            detail="Akses ditolak: aksi penerbitan memerlukan X-Operator-Token yang valid.",
        )


@app.get("/api/health")
async def health() -> Dict[str, Any]:
    return {
        "status": "ok",
        "mode": magma_client.mode,
        "engine": "deterministic-rule-based",
        "has_credentials": bool(magma_client._bearer_token or (magma_client.app_id and magma_client.secret_key)),
        "last_live_error": magma_client._last_live_error,
        "sumber": OFFICIAL_SOURCE_LABEL,
        "disclaimer": OFFICIAL_DISCLAIMER,
    }


@app.get("/api/volcanoes")
async def list_volcanoes() -> Dict[str, Any]:
    return {"volcanoes": magma_client.list_volcanoes()}


@app.get("/api/history")
async def get_history() -> Dict[str, Any]:
    return magma_client.get_national_history()


@app.get("/api/poster.png")
async def get_poster_png(volcano: str = Query(default="tangkuban_parahu")):
    var_data = await magma_client.get_latest_var(volcano_id=volcano)
    geo = parse_geo_hazards(var_data)
    png = await generate_hazard_poster_png(var_data, geo["desa_terpetakan"])
    return Response(content=png, media_type="image/png")


@app.get("/api/dashboard")
async def get_dashboard_state(
    volcano: str = Query(default="tangkuban_parahu"),
) -> Dict[str, Any]:
    var_data = await magma_client.get_latest_var(volcano_id=volcano)
    geo = parse_geo_hazards(var_data)
    generated = build_mitigation_article(var_data, geo)
    integrity = validate_output_integrity(var_data, generated)
    return {
        "volcanoes": magma_client.list_volcanoes(),
        "var": var_data,
        "geo_parser": geo,
        "mitigation_engine": generated,
        "integrity_check": integrity,
        "riwayat_siaran": BROADCAST_HISTORY[-5:],
    }


@app.get("/feed.xml")
async def rss_feed(request: Request):
    """Open-source RSS 2.0 feed of verified volcano mitigation articles."""
    base_url = str(request.base_url).rstrip("/")
    items_xml: List[str] = []
    for meta in magma_client.list_volcanoes():
        var_data = await magma_client.get_latest_var(volcano_id=meta["id"])
        geo = parse_geo_hazards(var_data)
        generated = build_mitigation_article(var_data, geo)
        art = generated["artikel"]
        desc = (
            f"{art['bahasa_awam']} "
            f"Area bahaya: {var_data['radius_utama_km']} km &amp; sektoral {var_data['radius_sektoral_km']} km {var_data['arah_sektoral']}. "
            f"Sumber: {OFFICIAL_SOURCE_LABEL}. Bukan kanal peringatan resmi PVMBG."
        )
        items_xml.append(
            f"    <item>\n"
            f"      <title>{escape(art['judul'])}</title>\n"
            f"      <link>{escape(base_url)}/?volcano={escape(meta['id'])}</link>\n"
            f"      <guid isPermaLink=\"false\">volcaalert-{escape(meta['id'])}-{escape(var_data['waktu_rilis'])}</guid>\n"
            f"      <description>{escape(desc)}</description>\n"
            f"    </item>"
        )
    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<rss version="2.0">\n'
        "  <channel>\n"
        "    <title>VolcaAlert - Saluran Mitigasi Gunung Api Open Source</title>\n"
        f"    <link>{escape(base_url)}/</link>\n"
        "    <description>Sumber: MAGMA Indonesia, PVMBG. Aplikasi independen open source, bukan kanal peringatan resmi PVMBG.</description>\n"
        "    <language>id-ID</language>\n"
        + "\n".join(items_xml)
        + "\n  </channel>\n</rss>\n"
    )
    return Response(content=xml, media_type="application/rss+xml; charset=utf-8")


@app.post("/api/operator/broadcast")
async def operator_broadcast(
    volcano: str = Query(default="tangkuban_parahu"),
    x_operator_token: Optional[str] = Header(default=None),
) -> Dict[str, Any]:
    _verify_operator(x_operator_token)
    var_data = await magma_client.get_latest_var(volcano_id=volcano)
    geo = parse_geo_hazards(var_data)
    generated = build_mitigation_article(var_data, geo)
    integrity = validate_output_integrity(var_data, generated)
    verified = integrity["output_terverifikasi"]

    dispatches = await dispatch_notifications(
        title=f"{var_data['level_aktivitas']} - {var_data['gunung']}",
        message_wa=verified["pesan_5_detik"],
        sms_2g=verified["sms_2g"],
        target_villages=geo["desa_terpetakan"],
    )
    record = {
        "gunung": var_data["gunung"],
        "status": var_data["level_aktivitas"],
        "lulus_integritas": integrity["lulus_semua"],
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
        return JSONResponse({"message": "VolcaAlert API aktif. Buka /docs untuk Swagger UI."})
    return FileResponse(str(idx))
