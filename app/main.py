"""SIAGA MAGMA - Open-Source FastAPI Backend & Interactive Web App.

Complies with MAGMA API Hackathon 2026:
- Pasal 2.5 & 2.6: Backend-only MAGMA API proxy & credential isolation.
- Pasal 3.2 & 3.4: Cached polling (>= 3s) & max 1 login/hour.
- Pasal 7.1: Strict Pydantic input validation, authenticated operator endpoints, security headers.
- Pasal 8.1 & 8.5: Mandatory PVMBG attribution, timestamps, and non-official disclaimer.
- Pasal 10: 100% open-source runtime & pluggable open-source notification adapters.
"""

from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Any, Dict, List, Optional

from dotenv import load_dotenv
from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, field_validator

from app.agentic_pipeline import (
    answer_citizen_question,
    classify_point,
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
        "Aplikasi independen berbasis Agentic AI & Auto-Failover SMS 2G. "
        "Sumber data: MAGMA Indonesia, PVMBG. Bukan merupakan kanal peringatan resmi PVMBG."
    ),
)

magma_client = MagmaApiClient()
OPERATOR_TOKEN = os.getenv("OPERATOR_ADMIN_TOKEN", "siaga-demo-operator-2026").strip()

# In-memory simulation registry & broadcast log (zero PII persisted to disk)
REGISTERED_CITIZENS: List[Dict[str, Any]] = []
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
            detail="Akses ditolak: fungsi administrasi operator memerlukan X-Operator-Token yang valid (Pasal 7.1).",
        )


# ---- Pydantic Input Models (Strict Validation per Pasal 7.1) ----

class CitizenRegisterRequest(BaseModel):
    desa: str = Field(..., min_length=3, max_length=120)
    lat: float = Field(..., ge=-11.5, le=6.5)
    lon: float = Field(..., ge=94.5, le=141.5)
    nomor_hp: str = Field(..., min_length=9, max_length=18)
    sms_failover: bool = True
    kategori: str = Field(default="Warga Desa", pattern=r"^(Warga Desa|Perangkat / Relawan)$")

    @field_validator("nomor_hp")
    @classmethod
    def validate_phone(cls, v: str) -> str:
        cleaned = re.sub(r"[\s\-]", "", v)
        if not re.match(r"^(08|\+628|628)[0-9]{7,13}$", cleaned):
            raise ValueError("Format nomor HP Indonesia tidak valid (contoh: 0812-3456-7890).")
        return cleaned


class CitizenChatRequest(BaseModel):
    pertanyaan: str = Field(..., min_length=2, max_length=280)


class GeoCheckRequest(BaseModel):
    lat: float = Field(..., ge=-11.5, le=6.5)
    lon: float = Field(..., ge=94.5, le=141.5)


# ---- Public Read & Citizen Endpoints ----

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
    """Auto-generated OpenStreetMap + BPPTKG hazard poster PNG for WhatsApp Channel / Matrix / ntfy."""
    var_data = await magma_client.get_latest_var()
    s1 = stage1_watcher_geoparser(var_data)
    png = await generate_hazard_poster_png(var_data, s1["desa_terpetakan"])
    return Response(content=png, media_type="image/png")


@app.get("/api/dashboard")
async def get_dashboard_state() -> Dict[str, Any]:
    """Return cached MAGMA VAR payload + full 3-stage Agentic Guardrail output."""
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
        "total_warga_terdaftar": len(REGISTERED_CITIZENS),
    }


@app.post("/api/citizen/geocheck")
async def citizen_geocheck(req: GeoCheckRequest) -> Dict[str, Any]:
    var_data = await magma_client.get_latest_var()
    res = classify_point(req.lat, req.lon, var_data)
    res["atribusi"] = var_data["atribusi"]
    return res


@app.post("/api/citizen/chat")
async def citizen_chat(req: CitizenChatRequest) -> Dict[str, Any]:
    var_data = await magma_client.get_latest_var()
    reply, guardrail_triggered = answer_citizen_question(req.pertanyaan, var_data)
    return {
        "jawaban": reply,
        "guardrail_prediksi_aktif": guardrail_triggered,
        "atribusi": var_data["atribusi"],
    }


@app.post("/api/citizen/register")
async def citizen_register(req: CitizenRegisterRequest) -> Dict[str, Any]:
    var_data = await magma_client.get_latest_var()
    geo = classify_point(req.lat, req.lon, var_data)
    # Mask phone number before returning/storing in demo memory
    masked = req.nomor_hp[:4] + "****" + req.nomor_hp[-3:]
    entry = {
        "desa": req.desa,
        "nomor_hp_terlindung": masked,
        "sms_failover": req.sms_failover,
        "kategori": req.kategori,
        "zona": geo["label_awam"],
        "jarak_km": geo["jarak_km"],
    }
    REGISTERED_CITIZENS.append(entry)
    return {
        "status": "TERDAFTAR",
        "pesan": f"Peringatan dini aktif untuk {req.desa} ({geo['label_awam']}).",
        "ringkasan": entry,
        "atribusi": var_data["atribusi"],
    }


# ---- Authenticated Operator Endpoints (Pasal 7.1) ----

@app.post("/api/operator/broadcast")
async def operator_broadcast(
    x_operator_token: Optional[str] = Header(default=None),
) -> Dict[str, Any]:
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


@app.post("/api/operator/resend-sms")
async def operator_resend_sms(
    x_operator_token: Optional[str] = Header(default=None),
) -> Dict[str, Any]:
    _verify_operator(x_operator_token)
    var_data = await magma_client.get_latest_var()
    s1 = stage1_watcher_geoparser(var_data)
    s2 = await stage2_georag_writer(var_data)
    s3 = stage3_fact_checker(var_data, s2["draf"])
    sms = s3["output_terverifikasi"]["sms_2g"]
    targets = [v["nama"] for v in s1["desa_terpetakan"] if not v["bts_data_ok"]]
    return {
        "ok": True,
        "adapter": "gammu_sms (Open-Source GSM-7 2G)",
        "target_desa": targets,
        "payload_sms": sms,
        "panjang_karakter": f"{len(sms)}/160",
        "atribusi": var_data["atribusi"],
    }


# ---- Static Civic Daylight Frontend ----

if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


@app.get("/")
async def index():
    idx = STATIC_DIR / "index.html"
    if not idx.exists():
        return JSONResponse({"message": "SIAGA MAGMA API aktif. Buka /docs untuk Swagger UI."})
    return FileResponse(str(idx))

