"""Open-Source Automatic Hazard Map Poster Generator (BMKG ShakeMap-style PNG).

Fetches OpenStreetMap tiles (ODbL) via httpx (with graceful offline fallback) and
renders concentric BPPTKG hazard zones, 6 km SW-NE sector, village markers,
4-level color scale bar, and mandatory Pasal 8.1 attribution using Pillow (HPND).
"""

from __future__ import annotations

import asyncio
import io
import math
import time
from typing import Any, Dict, List, Optional, Tuple

import httpx
from PIL import Image, ImageDraw, ImageFont

_POSTER_CACHE: Dict[str, Tuple[float, bytes]] = {}
_TILE_SIZE = 256


def _load_font(size: int, bold: bool = False) -> ImageFont.ImageFont:
    paths = (
        [r"C:\Windows\Fonts\segoeuib.ttf", r"C:\Windows\Fonts\arialbd.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]
        if bold
        else [r"C:\Windows\Fonts\segoeui.ttf", r"C:\Windows\Fonts\arial.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]
    )
    for p in paths:
        try:
            return ImageFont.truetype(p, size)
        except OSError:
            continue
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def _latlon_to_world_px(lat: float, lon: float, zoom: int) -> Tuple[float, float]:
    n = 2.0 ** zoom
    x = (lon + 180.0) / 360.0 * n * _TILE_SIZE
    lat_rad = math.radians(lat)
    y = (1.0 - math.log(math.tan(lat_rad) + 1.0 / math.cos(lat_rad)) / math.pi) / 2.0 * n * _TILE_SIZE
    return x, y


async def _fetch_osm_basemap(lat: float, lon: float, zoom: int, width: int, height: int) -> Image.Image:
    cx, cy = _latlon_to_world_px(lat, lon, zoom)
    left, top = cx - width / 2.0, cy - height / 2.0
    tx_min = int(math.floor(left / _TILE_SIZE))
    tx_max = int(math.floor((left + width) / _TILE_SIZE))
    ty_min = int(math.floor(top / _TILE_SIZE))
    ty_max = int(math.floor((top + height) / _TILE_SIZE))

    canvas = Image.new("RGBA", (width, height), (218, 234, 246, 255))
    headers = {"User-Agent": "VolcaAlert-OpenSource-Hackathon/1.0 (+https://github.com/rivzee/VolcaAlert)"}
    coords = [(tx, ty) for tx in range(tx_min, tx_max + 1) for ty in range(ty_min, ty_max + 1)]

    async def _get_tile(client: httpx.AsyncClient, tx: int, ty: int):
        url = f"https://tile.openstreetmap.org/{zoom}/{tx}/{ty}.png"
        try:
            r = await client.get(url)
            if r.status_code == 200:
                return tx, ty, r.content
        except Exception:
            return None
        return None

    async with httpx.AsyncClient(timeout=3.0, headers=headers) as client:
        results = await asyncio.gather(*(_get_tile(client, tx, ty) for tx, ty in coords))

    for item in results:
        if not item:
            continue
        tx, ty, raw = item
        try:
            tile = Image.open(io.BytesIO(raw)).convert("RGBA")
            ox = int(round(tx * _TILE_SIZE - left))
            oy = int(round(ty * _TILE_SIZE - top))
            canvas.paste(tile, (ox, oy))
        except Exception:
            continue
    return canvas


async def generate_hazard_poster_png(var_data: Dict[str, Any], villages: List[Dict[str, Any]]) -> bytes:
    """Render a ShakeMap-style PNG poster ready for Channel broadcast / download."""
    vid = str(var_data.get("id", "lewotobi"))
    now = time.time()
    if vid in _POSTER_CACHE and (now - _POSTER_CACHE[vid][0]) < 60:
        return _POSTER_CACHE[vid][1]

    W, H = 900, 740
    MAP_X, MAP_Y, MAP_W, MAP_H = 24, 96, 852, 470
    ZOOM = 12

    k = var_data["koordinat"]
    lat0, lon0 = float(k["lat"]), float(k["lon"])

    poster = Image.new("RGBA", (W, H), (255, 255, 255, 255))
    pd = ImageDraw.Draw(poster)

    f_title = _load_font(22, bold=True)
    f_sub = _load_font(14, bold=False)
    f_b13 = _load_font(13, bold=True)
    f_b11 = _load_font(11, bold=True)

    # Top Header Banner
    pd.rectangle([0, 0, W, 82], fill=(15, 23, 42, 255))
    pd.rectangle([0, 78, W, 82], fill=(244, 140, 86, 255))
    pd.text((24, 16), f"VOLCAALERT  |  PETA AREA BAHAYA {var_data['gunung'].upper()}", font=f_title, fill=(255, 255, 255, 255))
    pd.text(
        (24, 48),
        f"{var_data['level_aktivitas']}  •  Kolom Abu: {var_data['kolom_abu']}  •  Tremor: {var_data['kegempaan']['tremor_amplitudo_mm']} mm  •  {var_data['waktu_rilis']}",
        font=f_sub,
        fill=(254, 215, 170, 255),
    )

    # Real OpenStreetMap Basemap + Overlay Layers
    basemap = await _fetch_osm_basemap(lat0, lon0, ZOOM, MAP_W, MAP_H)
    overlay = Image.new("RGBA", (MAP_W, MAP_H), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)

    cx0, cy0 = _latlon_to_world_px(lat0, lon0, ZOOM)
    left0, top0 = cx0 - MAP_W / 2.0, cy0 - MAP_H / 2.0

    def to_px(la: float, lo: float) -> Tuple[float, float]:
        wx, wy = _latlon_to_world_px(la, lo, ZOOM)
        return wx - left0, wy - top0

    # Meters per pixel at lat0 & ZOOM
    mpp = 156543.03392 * math.cos(math.radians(lat0)) / (2.0 ** ZOOM)
    center_x, center_y = MAP_W / 2.0, MAP_H / 2.0

    def km_to_px(km: float) -> float:
        return (km * 1000.0) / mpp

    # Concentric BPPTKG rings (8 km Green, 6.5 km Yellow)
    for km, fill_c, out_c in [
        (8.0, (70, 181, 56, 52), (70, 181, 56, 220)),
        (6.5, (250, 204, 21, 58), (202, 138, 4, 220)),
    ]:
        r = km_to_px(km)
        od.ellipse([center_x - r, center_y - r, center_x + r, center_y + r], fill=fill_c, outline=out_c, width=2)

    # Sectoral Wedges (dynamic per volcano)
    r_sect = km_to_px(float(var_data["radius_sektoral_km"]))
    for start_deg, end_deg in var_data.get("sektor_sudut", [(195, 255), (15, 75)]):
        pts = [(center_x, center_y)]
        for deg in range(start_deg, end_deg + 1, 3):
            rad = math.radians(deg)
            pts.append((center_x + r_sect * math.sin(rad), center_y - r_sect * math.cos(rad)))
        od.polygon(pts, fill=(244, 140, 86, 120), outline=(194, 65, 12, 235))

    # 5.0 km Core Sterile Circle
    r_main = km_to_px(float(var_data["radius_utama_km"]))
    od.ellipse(
        [center_x - r_main, center_y - r_main, center_x + r_main, center_y + r_main],
        fill=(220, 38, 38, 82),
        outline=(220, 38, 38, 240),
        width=3,
    )

    # Villages + Evacuation lines to Posko Boru
    boru = next((v for v in villages if v.get("is_posko")), None)
    boru_px = to_px(boru["lat"], boru["lon"]) if boru else None
    for v in villages:
        vx, vy = to_px(v["lat"], v["lon"])
        col = (43, 122, 33, 255) if v.get("is_posko") else ((220, 38, 38, 255) if not v["bts_data_ok"] else (194, 65, 12, 255))
        if not v.get("is_posko") and v["zona"] == "KRB III" and boru_px:
            od.line([vx, vy, boru_px[0], boru_px[1]], fill=(43, 122, 33, 220), width=3)
        od.ellipse([vx - 7, vy - 7, vx + 7, vy + 7], fill=col, outline=(255, 255, 255, 255), width=2)
        if v.get("is_posko") or v["id"] in ("klatanlo", "dulipali"):
            lbl = f"{'Posko Boru' if v.get('is_posko') else v['nama'].replace('Desa ', '')} ({v['jarak_km']} km)"
            tw = od.textbbox((0, 0), lbl, font=f_b11)[2]
            if v.get("is_posko"):
                lx, ly = int(vx - tw - 12), int(vy - 10)
            elif v["id"] == "dulipali":
                lx, ly = int(vx + 10), int(vy - 14)
            else:
                lx, ly = int(vx - tw - 10), int(vy + 8)
            od.rounded_rectangle([lx - 5, ly - 2, lx + tw + 5, ly + 15], radius=4, fill=(15, 23, 42, 225))
            od.text((lx, ly), lbl, font=f_b11, fill=(255, 255, 255, 255))

    # Center LVL Badge (dynamic Level II / III / IV)
    lvl_k = int(var_data.get("level_kode", 3))
    lvl_rom = {1: "I", 2: "II", 3: "III", 4: "IV"}.get(lvl_k, "III")
    badge_bg = {1: (70, 181, 56, 255), 2: (250, 204, 21, 255), 3: (220, 38, 38, 255), 4: (220, 38, 38, 255)}[lvl_k]
    badge_fg = (15, 23, 42, 255) if lvl_k in (1, 2) else (255, 255, 255, 255)
    od.ellipse([center_x - 20, center_y - 20, center_x + 20, center_y + 20], fill=badge_bg, outline=(255, 255, 255, 255), width=3)
    btxt = f"LVL {lvl_rom}"
    btw = od.textbbox((0, 0), btxt, font=f_b11)[2]
    od.text((center_x - btw / 2, center_y - 7), btxt, font=f_b11, fill=badge_fg)

    combined_map = Image.alpha_composite(basemap, overlay)
    poster.paste(combined_map, (MAP_X, MAP_Y))
    pd.rectangle([MAP_X, MAP_Y, MAP_X + MAP_W, MAP_Y + MAP_H], outline=(203, 213, 225, 255), width=2)

    # Bottom 4-Level BPPTKG Color Scale Bar
    scale_y = MAP_Y + MAP_H + 14
    scales = [
        ("LEVEL I (NORMAL)", (70, 181, 56, 255), (15, 23, 42, 255)),
        ("LEVEL II (WASPADA)", (250, 204, 21, 255), (15, 23, 42, 255)),
        ("LEVEL III (SIAGA)", (244, 140, 86, 255), (15, 23, 42, 255)),
        ("LEVEL IV (AWAS)", (220, 38, 38, 255), (255, 255, 255, 255)),
    ]
    sw = (MAP_W - 24) // 4
    for i, (txt, bg, fg) in enumerate(scales):
        sx = MAP_X + i * (sw + 8)
        pd.rounded_rectangle([sx, scale_y, sx + sw, scale_y + 38], radius=8, fill=bg)
        tw = pd.textbbox((0, 0), txt, font=f_b13)[2]
        pd.text((sx + (sw - tw) // 2, scale_y + 10), txt, font=f_b13, fill=fg)

    # Mandatory Pasal 8.1 Attribution Footer
    fy = scale_y + 52
    pd.text(
        (MAP_X, fy),
        f"Area Bahaya Resmi: Radius {var_data['radius_utama_km']} km & Sektoral {var_data['radius_sektoral_km']} km {var_data['arah_sektoral']}  |  VONA: {var_data['kode_vona']}",
        font=f_b13,
        fill=(15, 23, 42, 255),
    )
    pd.text(
        (MAP_X, fy + 24),
        "Sumber: MAGMA Indonesia, PVMBG (Bukan kanal peringatan resmi PVMBG)  |  Peta: © OpenStreetMap (ODbL)",
        font=f_sub,
        fill=(71, 85, 105, 255),
    )

    buf = io.BytesIO()
    poster.convert("RGB").save(buf, format="PNG", optimize=True)
    png_bytes = buf.getvalue()
    _POSTER_CACHE[vid] = (now, png_bytes)
    return png_bytes

