import json
import os
import re
import subprocess
import sys
from pathlib import Path

FIGCRAFT_CLI = r"C:\Program Files\ArtCraft\FigCraft\figcraft-cli.exe"
OUT_DIR = Path(r"d:\Magma")
SCRIPTS_DIR = OUT_DIR / "scripts"
EXPORTS_DIR = OUT_DIR / "exports"
FRAMES_DIR = EXPORTS_DIR / "frames"
COMMANDS_JSON = SCRIPTS_DIR / "magma_commands.json"
FIGCRAFT_FILE = OUT_DIR / "magma-siaga.figcraft"

# Fonts built into FigCraft (--no-system-fonts guarantees exact rendering)
FONT_SANS = "Open Sans"
FONT_SERIF = "Merriweather"
FONT_MONO = "Liberation Mono"

EMOJI_RE = re.compile(
    "["
    "\U0001F300-\U0001F9FF"
    "\U00002600-\U000027BF"
    "\U0001FA00-\U0001FAFF"
    "]",
    flags=re.UNICODE,
)


def assert_clean_copy(obj, path="root"):
    """Verify R-02 (no em/en dashes) and no decorative emojis in any UI string."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            assert_clean_copy(v, f"{path}.{k}")
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            assert_clean_copy(v, f"{path}[{i}]")
    elif isinstance(obj, str):
        if "\u2014" in obj or "\u2013" in obj:
            raise ValueError(f"Forbidden em/en dash found at {path}: {obj!r}")
        if EMOJI_RE.search(obj):
            raise ValueError(f"Forbidden emoji found at {path}: {obj!r}")


def text_node(
    name,
    characters,
    font_size=13,
    font_weight=400,
    fill="#0F172A",
    font_family=FONT_SANS,
    line_height="145%",
    fill_h=True,
    align="left",
    x=None,
    y=None,
    width=None,
    letter_spacing=None,
):
    props = {
        "fontFamily": font_family,
        "fontSize": font_size,
        "fontWeight": font_weight,
        "lineHeight": line_height,
        "fill": fill,
        "textAlign": align,
    }
    if letter_spacing is not None:
        props["letterSpacing"] = letter_spacing
    if fill_h:
        props["sizingH"] = "fill"
        props["textAutoResize"] = "height"
    else:
        props["textAutoResize"] = "widthAndHeight"

    node = {
        "type": "text",
        "name": name,
        "characters": characters,
        "props": props,
    }
    if x is not None:
        node["x"] = x
    if y is not None:
        node["y"] = y
    if width is not None:
        node["width"] = width
        if not fill_h:
            props["textAutoResize"] = "height"
    return node


def pill_badge(name, label, bg, fg, stroke=None, font_size=11, font_weight=700, pad_h=10, pad_v=4, radius=6):
    props = {
        "layout": "horizontal",
        "mainAlign": "center",
        "crossAlign": "center",
        "padding": [pad_v, pad_h, pad_v, pad_h],
        "sizingH": "hug",
        "sizingV": "hug",
        "fill": bg,
        "cornerRadius": radius,
    }
    if stroke:
        props["stroke"] = stroke
        props["strokeWeight"] = 1
    return {
        "type": "frame",
        "name": name,
        "props": props,
        "children": [
            text_node(
                f"{name} Label",
                label,
                font_size=font_size,
                font_weight=font_weight,
                fill=fg,
                line_height="120%",
                fill_h=False,
            )
        ],
    }


def vframe(
    name,
    children,
    gap=8,
    padding=0,
    fill=None,
    stroke=None,
    stroke_weight=1,
    radius=0,
    sizing_h="fill",
    sizing_v="hug",
    width=None,
    height=None,
    main_align="min",
    cross_align="min",
    clip=False,
):
    props = {
        "layout": "vertical",
        "gap": gap,
        "padding": padding,
        "sizingH": sizing_h,
        "sizingV": sizing_v,
        "mainAlign": main_align,
        "crossAlign": cross_align,
        "clip": clip,
    }
    if fill:
        props["fill"] = fill
    else:
        props["fill"] = "none"
    if stroke:
        props["stroke"] = stroke
        props["strokeWeight"] = stroke_weight
    if radius:
        props["cornerRadius"] = radius

    node = {"type": "frame", "name": name, "props": props, "children": children}
    if width is not None:
        node["width"] = width
    if height is not None:
        node["height"] = height
    return node


def hframe(
    name,
    children,
    gap=8,
    padding=0,
    fill=None,
    stroke=None,
    stroke_weight=1,
    radius=0,
    sizing_h="fill",
    sizing_v="hug",
    width=None,
    height=None,
    main_align="min",
    cross_align="center",
    clip=False,
):
    props = {
        "layout": "horizontal",
        "gap": gap,
        "padding": padding,
        "sizingH": sizing_h,
        "sizingV": sizing_v,
        "mainAlign": main_align,
        "crossAlign": cross_align,
        "clip": clip,
    }
    if fill:
        props["fill"] = fill
    else:
        props["fill"] = "none"
    if stroke:
        props["stroke"] = stroke
        props["strokeWeight"] = stroke_weight
    if radius:
        props["cornerRadius"] = radius

    node = {"type": "frame", "name": name, "props": props, "children": children}
    if width is not None:
        node["width"] = width
    if height is not None:
        node["height"] = height
    return node


def kv_row(label, value, value_color="#F1F5F9", label_color="#94A3B8", mono=False, bg="#0D1117", stroke="#1E293B"):
    return hframe(
        f"KV {label}",
        [
            text_node("Key", label, font_size=12, font_weight=600, fill=label_color, fill_h=False),
            text_node(
                "Val",
                value,
                font_size=12,
                font_weight=600,
                fill=value_color,
                font_family=FONT_MONO if mono else FONT_SANS,
                fill_h=False,
            ),
        ],
        gap=8,
        padding=[7, 10, 7, 10],
        fill=bg,
        stroke=stroke,
        radius=6,
        main_align="spaceBetween",
    )


def build_frame_1():
    """01 - Command Center & Agentic Guardrail (1440 x 980, Dark Tactical)."""
    top_bar = hframe(
        "Top Bar",
        [
            hframe(
                "Brand Left",
                [
                    pill_badge("Logo Slot", "[LOGO]", "#1E293B", "#F8FAFC", stroke="#334155", font_size=11, pad_h=8, pad_v=4, radius=6),
                    vframe(
                        "Brand Titles",
                        [
                            text_node("Product Name", "SIAGA MAGMA", font_size=16, font_weight=700, fill="#F8FAFC", line_height="115%", fill_h=False),
                            text_node("Product Sub", "Integrasi API Resmi PVMBG Badan Geologi", font_size=11, font_weight=400, fill="#94A3B8", line_height="115%", fill_h=False),
                        ],
                        gap=1,
                        sizing_h="hug",
                    ),
                ],
                gap=10,
                sizing_h="hug",
            ),
            hframe(
                "Nav Tabs",
                [
                    pill_badge("Tab Active", "Pemantauan VAR & Agen", "#1E293B", "#FDBA74", stroke="#EA580C", font_size=12, font_weight=600, pad_h=12, pad_v=6, radius=8),
                    pill_badge("Tab 2", "Distribusi WA & SMS", "#0D1117", "#94A3B8", stroke="#263040", font_size=12, font_weight=500, pad_h=12, pad_v=6, radius=8),
                    pill_badge("Tab 3", "Peta Zona KRB", "#0D1117", "#94A3B8", stroke="#263040", font_size=12, font_weight=500, pad_h=12, pad_v=6, radius=8),
                ],
                gap=8,
                sizing_h="hug",
            ),
            hframe(
                "Operator Right",
                [
                    pill_badge("Sim Tag", "[DATA SIMULASI DEMO - VAR PVMBG]", "#172554", "#93C5FD", stroke="#1D4ED8", font_size=11, font_weight=600, pad_h=10, pad_v=5, radius=6),
                    hframe(
                        "Operator Pill",
                        [
                            pill_badge("Avatar Initial", "OP", "#334155", "#F8FAFC", font_size=11, font_weight=700, pad_h=7, pad_v=4, radius=99),
                            text_node("Op Name", "Operator Piket [BPBD]", font_size=12, font_weight=600, fill="#E2E8F0", fill_h=False),
                        ],
                        gap=8,
                        sizing_h="hug",
                    ),
                ],
                gap=12,
                sizing_h="hug",
            ),
        ],
        gap=16,
        padding=[12, 24, 12, 24],
        fill="#151B24",
        stroke="#263040",
        sizing_h="fill",
        sizing_v="fixed",
        height=64,
        main_align="spaceBetween",
    )

    alert_strip = hframe(
        "Alert Context Strip",
        [
            hframe(
                "Volcano Identity",
                [
                    pill_badge("Level Pill", "LEVEL III (SIAGA)", "#431407", "#FDBA74", stroke="#EA580C", font_size=12, font_weight=700, pad_h=10, pad_v=5, radius=6),
                    text_node("Volcano Name", "G. Lewotobi Laki-laki (Flores Timur, NTT)", font_size=14, font_weight=700, fill="#F8FAFC", fill_h=False),
                    text_node("Coords", "-8.5389, 122.7750", font_size=12, font_weight=400, fill="#CBD5E1", font_family=FONT_MONO, fill_h=False),
                ],
                gap=12,
                sizing_h="hug",
            ),
            hframe(
                "Official Rec Strip",
                [
                    text_node("VAR Time", "Rilis VAR: 2026-12-09 14:20 WITA", font_size=12, font_weight=600, fill="#FDBA74", font_family=FONT_MONO, fill_h=False),
                    text_node("Rec Text", "Rekomendasi PVMBG: Steril Radius 5.0 km & Sektoral 6.0 km Barat Daya - Timur Laut", font_size=12, font_weight=600, fill="#F8FAFC", fill_h=False),
                ],
                gap=16,
                sizing_h="hug",
            ),
        ],
        gap=16,
        padding=[10, 24, 10, 24],
        fill="#1C1410",
        stroke="#7C2D12",
        sizing_h="fill",
        sizing_v="fixed",
        height=52,
        main_align="spaceBetween",
    )

    # Column 1: Input API MAGMA + Seismogram & KRB Mini-Radar (width 368)
    seismogram_canvas = {
        "type": "frame",
        "name": "Seismogram & KRB Vector Box",
        "width": 336,
        "height": 176,
        "props": {
            "layout": None,
            "sizingH": "fill",
            "sizingV": "fixed",
            "fill": "#090D12",
            "stroke": "#263040",
            "strokeWeight": 1,
            "cornerRadius": 8,
            "clip": True,
        },
        "children": [
            text_node("Seis Label", "SEISMOGRAM & RADAR SEKTORAL KRB", font_size=10, font_weight=700, fill="#94A3B8", font_family=FONT_MONO, fill_h=False, x=12, y=10),
            # Seismogram waveform vector on left
            {
                "type": "vector",
                "name": "Seismogram Waveform",
                "x": 12,
                "y": 46,
                "path": "M 0 32 L 16 32 L 22 26 L 28 38 L 34 30 L 42 32 L 50 18 L 56 46 L 62 12 L 68 52 L 74 22 L 80 42 L 86 28 L 94 32 L 106 32 L 112 20 L 118 44 L 124 8 L 130 56 L 136 16 L 142 46 L 148 28 L 158 32 L 172 32 L 178 24 L 184 40 L 190 32",
                "closed": False,
                "props": {"stroke": "#EA580C", "strokeWeight": 2, "fill": "none"},
            },
            text_node("Seis Meta", "Tremor: 4 mm | 8x V. Dalam", font_size=11, font_weight=400, fill="#CBD5E1", font_family=FONT_MONO, fill_h=False, x=12, y=146),
            # Sectoral KRB mini radar on right
            {
                "type": "ellipse",
                "name": "KRB 6km Ring",
                "x": 222,
                "y": 36,
                "width": 96,
                "height": 96,
                "props": {"fill": "#431407", "stroke": "#EA580C", "strokeWeight": 1.5, "dashes": [4, 3]},
            },
            {
                "type": "ellipse",
                "name": "KRB 5km Ring",
                "x": 236,
                "y": 50,
                "width": 68,
                "height": 68,
                "props": {"fill": "#7C2D12", "stroke": "#FDBA74", "strokeWeight": 1.5},
            },
            {
                "type": "polygon",
                "name": "Volcano Peak",
                "x": 261,
                "y": 75,
                "width": 18,
                "height": 16,
                "props": {"pointCount": 3, "fill": "#F8FAFC"},
            },
            text_node("Radar Tag", "5-6 km BD-TL", font_size=10, font_weight=700, fill="#FDBA74", font_family=FONT_MONO, fill_h=False, x=230, y=146),
        ],
    }

    col1 = vframe(
        "Col 1 - Input API MAGMA",
        [
            hframe(
                "Col 1 Header",
                [
                    text_node("Col 1 Title", "1. Input API MAGMA (VAR)", font_size=15, font_weight=700, fill="#F8FAFC", fill_h=False),
                    pill_badge("JSON Tag", "JSON LIVE", "#052E16", "#86EFAC", stroke="#166534", font_size=10, pad_h=8, pad_v=3),
                ],
                main_align="spaceBetween",
            ),
            vframe(
                "VAR Payload Card",
                [
                    text_node("Payload Sub", "Endpoint: /api/v1/var/lewotobi-laki-laki", font_size=11, font_weight=400, fill="#94A3B8", font_family=FONT_MONO),
                    kv_row("gunung", "Lewotobi Laki-laki", "#F8FAFC", mono=True),
                    kv_row("level_aktivitas", "Level III (Siaga)", "#FDBA74", mono=True),
                    kv_row("kolom_abu", "800 m Kelabu ke Barat Daya", "#F1F5F9", mono=True),
                    kv_row("kegempaan", "14x Guguran, 8x V. Dalam", "#F1F5F9", mono=True),
                    kv_row("radius_steril", "5.0 km | Sektoral 6.0 km BD-TL", "#FDBA74", mono=True),
                    kv_row("kode_vona", "ORANGE (Abu Vulkanik)", "#FDBA74", mono=True),
                ],
                gap=8,
                padding=14,
                fill="#151B24",
                stroke="#263040",
                radius=10,
            ),
            seismogram_canvas,
            vframe(
                "Source Note",
                [
                    text_node(
                        "Source Text",
                        "Catatan Sumber: Seluruh parameter berasal dari rilis resmi PVMBG. Sistem tidak memprediksi jam letusan.",
                        font_size=12,
                        font_weight=400,
                        fill="#94A3B8",
                    )
                ],
                padding=12,
                fill="#151B24",
                stroke="#263040",
                radius=8,
            ),
        ],
        gap=12,
        sizing_h="fixed",
        sizing_v="fill",
        width=368,
    )

    # Column 2: Pipeline Agentic AI & Fact-Checker Guardrail (width 560)
    fact_rows = [
        ("Tingkat Status", "Level III (Siaga)", "Level III (Siaga)", "COCOK"),
        ("Radius Utama", "5.0 km", "5.0 km", "COCOK"),
        ("Zona Sektoral", "6.0 km BD-TL", "6.0 km BD-TL", "COCOK"),
        ("Klaim Jam Letusan", "Dilarang", "Tidak Ditemukan", "AMAN"),
    ]
    fact_table_children = [
        hframe(
            "Fact Header Row",
            [
                text_node("FH1", "Parameter", font_size=11, font_weight=700, fill="#94A3B8", width=130, fill_h=False),
                text_node("FH2", "JSON MAGMA", font_size=11, font_weight=700, fill="#94A3B8", width=120, fill_h=False),
                text_node("FH3", "Draf AI", font_size=11, font_weight=700, fill="#94A3B8", width=120, fill_h=False),
                text_node("FH4", "Status", font_size=11, font_weight=700, fill="#94A3B8", width=70, fill_h=False, align="right"),
            ],
            gap=8,
            padding=[6, 10, 6, 10],
            fill="#090D12",
            radius=6,
        )
    ]
    for param, api_val, ai_val, status in fact_rows:
        fact_table_children.append(
            hframe(
                f"Row {param}",
                [
                    text_node("P", param, font_size=12, font_weight=600, fill="#E2E8F0", width=130, fill_h=False),
                    text_node("API", api_val, font_size=11, font_weight=400, fill="#CBD5E1", font_family=FONT_MONO, width=120, fill_h=False),
                    text_node("AI", ai_val, font_size=11, font_weight=400, fill="#CBD5E1", font_family=FONT_MONO, width=120, fill_h=False),
                    pill_badge(f"Badge {param}", status, "#052E16", "#86EFAC", stroke="#166534", font_size=10, pad_h=8, pad_v=3),
                ],
                gap=8,
                padding=[7, 10, 7, 10],
                fill="#0D1117",
                stroke="#1E293B",
                radius=6,
                main_align="spaceBetween",
            )
        )

    col2 = vframe(
        "Col 2 - Agentic Pipeline & Guardrail",
        [
            hframe(
                "Col 2 Header",
                [
                    text_node("Col 2 Title", "2. Pipeline Agentic AI & Verifikasi Guardrail", font_size=15, font_weight=700, fill="#F8FAFC", fill_h=False),
                    pill_badge("Zero Hallucination", "GUARDRAIL AKTIF", "#172554", "#93C5FD", stroke="#1D4ED8", font_size=10, pad_h=8, pad_v=3),
                ],
                main_align="spaceBetween",
            ),
            # Agent 1
            vframe(
                "Agent 1 Card",
                [
                    hframe(
                        "A1 Head",
                        [
                            text_node("A1 Name", "Tahap 1: Watcher & Geo-Parser Agent", font_size=13, font_weight=700, fill="#F8FAFC", fill_h=False),
                            pill_badge("A1 Time", "SELESAI 0.4 DTK", "#1E293B", "#CBD5E1", font_size=10, pad_h=8, pad_v=3),
                        ],
                        main_align="spaceBetween",
                    ),
                    text_node(
                        "A1 Desc",
                        "Mendeteksi pembaruan VAR Level III dan memetakan poligon KRB III ke daftar desa terdampak (Dulipali, Klatanlo, Hokeng Jaya).",
                        font_size=12,
                        font_weight=400,
                        fill="#CBD5E1",
                    ),
                ],
                gap=6,
                padding=14,
                fill="#151B24",
                stroke="#263040",
                radius=10,
            ),
            # Agent 2
            vframe(
                "Agent 2 Card",
                [
                    hframe(
                        "A2 Head",
                        [
                            text_node("A2 Name", "Tahap 2: Geo-RAG Mitigation Writer Agent", font_size=13, font_weight=700, fill="#F8FAFC", fill_h=False),
                            pill_badge("A2 Time", "SELESAI 1.8 DTK", "#1E293B", "#CBD5E1", font_size=10, pad_h=8, pad_v=3),
                        ],
                        main_align="spaceBetween",
                    ),
                    text_node(
                        "A2 Desc",
                        "Menyusun Pesan Siaga Lapis-1 (WhatsApp & SMS 137 karakter) serta Artikel Edukasi Lapis-2 berdasarkan pedoman resmi SOP PVMBG dan BNPB.",
                        font_size=12,
                        font_weight=400,
                        fill="#CBD5E1",
                    ),
                ],
                gap=6,
                padding=14,
                fill="#151B24",
                stroke="#263040",
                radius=10,
            ),
            # Agent 3: Fact-Checker Guardrail
            vframe(
                "Agent 3 Card",
                [
                    hframe(
                        "A3 Head",
                        [
                            text_node("A3 Name", "Tahap 3: Fact-Checker Validator Agent", font_size=13, font_weight=700, fill="#86EFAC", fill_h=False),
                            pill_badge("A3 Pass", "LULUS 4/4 PARAMETER", "#052E16", "#86EFAC", stroke="#166534", font_size=10, pad_h=8, pad_v=3),
                        ],
                        main_align="spaceBetween",
                    ),
                    *fact_table_children,
                ],
                gap=8,
                padding=14,
                fill="#151B24",
                stroke="#166534",
                radius=10,
            ),
            vframe(
                "Fallback Protocol Box",
                [
                    text_node(
                        "Fallback Title",
                        "Protokol Proteksi Kegagalan (Deterministic Fallback)",
                        font_size=12,
                        font_weight=700,
                        fill="#FDBA74",
                    ),
                    text_node(
                        "Fallback Body",
                        "Jika ditemukan selisih angka radius, status, atau arah sektoral antara draf AI dan JSON MAGMA, sistem otomatis membatalkan teks AI dan mengirim Template Baku Resmi PVMBG.",
                        font_size=12,
                        font_weight=400,
                        fill="#CBD5E1",
                    ),
                ],
                gap=4,
                padding=12,
                fill="#1C1410",
                stroke="#7C2D12",
                radius=8,
            ),
        ],
        gap=12,
        sizing_h="fixed",
        sizing_v="fill",
        width=560,
    )

    # Column 3: Distribusi Desa KRB & Auto-Failover SMS (width 424)
    col3 = vframe(
        "Col 3 - Distribusi & Auto-Failover SMS",
        [
            hframe(
                "Col 3 Header",
                [
                    text_node("Col 3 Title", "3. Distribusi KRB & Failover SMS", font_size=15, font_weight=700, fill="#F8FAFC", fill_h=False),
                    pill_badge("Sim Dist", "[SIMULASI]", "#1E293B", "#94A3B8", font_size=10, pad_h=8, pad_v=3),
                ],
                main_align="spaceBetween",
            ),
            # Village 1
            vframe(
                "Desa Dulipali",
                [
                    hframe(
                        "V1 Top",
                        [
                            text_node("V1 Name", "Desa Dulipali (4.1 km)", font_size=13, font_weight=700, fill="#F8FAFC", fill_h=False),
                            pill_badge("V1 KRB", "KRB III", "#431407", "#FDBA74", stroke="#EA580C", font_size=10, pad_h=8, pad_v=3),
                        ],
                        main_align="spaceBetween",
                    ),
                    text_node("V1 Status", "Terkirim via WhatsApp + Voice Note (Lokal)", font_size=12, font_weight=600, fill="#86EFAC"),
                    text_node("V1 Meta", "Penerima terdaftar: [DATA SIMULASI WARGA] | Waktu: 14:21 WITA", font_size=11, font_weight=400, fill="#94A3B8"),
                ],
                gap=5,
                padding=12,
                fill="#151B24",
                stroke="#263040",
                radius=10,
            ),
            # Village 2 - Highlighted Failover
            vframe(
                "Desa Klatanlo Failover",
                [
                    hframe(
                        "V2 Top",
                        [
                            text_node("V2 Name", "Desa Klatanlo (4.6 km BD)", font_size=13, font_weight=700, fill="#F8FAFC", fill_h=False),
                            pill_badge("V2 Failover", "AUTO-FAILOVER SMS 2G", "#450A0A", "#FCA5A5", stroke="#DC2626", font_size=10, pad_h=8, pad_v=3),
                        ],
                        main_align="spaceBetween",
                    ),
                    text_node(
                        "V2 Status",
                        "WhatsApp Timeout > 120 dtk (BTS Data Gangguan) -> Dialihkan Otomatis ke Jalur SMS 2G",
                        font_size=12,
                        font_weight=600,
                        fill="#FDBA74",
                    ),
                    text_node("V2 Meta", "Status Gateway: Terkirim via SMS Seluler 2G | 14:23 WITA", font_size=11, font_weight=400, fill="#CBD5E1"),
                ],
                gap=5,
                padding=12,
                fill="#1E1418",
                stroke="#DC2626",
                radius=10,
            ),
            # Village 3
            vframe(
                "Desa Boru",
                [
                    hframe(
                        "V3 Top",
                        [
                            text_node("V3 Name", "Desa Boru (7.2 km)", font_size=13, font_weight=700, fill="#F8FAFC", fill_h=False),
                            pill_badge("V3 Zone", "ZONA POSKO", "#052E16", "#86EFAC", stroke="#166534", font_size=10, pad_h=8, pad_v=3),
                        ],
                        main_align="spaceBetween",
                    ),
                    text_node("V3 Status", "Siaga Persiapan Titik Pengungsian Terkirim via WA", font_size=12, font_weight=600, fill="#86EFAC"),
                    text_node("V3 Meta", "Koordinasi relawan & posko SDK Kemiri | 14:21 WITA", font_size=11, font_weight=400, fill="#94A3B8"),
                ],
                gap=5,
                padding=12,
                fill="#151B24",
                stroke="#263040",
                radius=10,
            ),
            # SMS Failover Payload Preview
            vframe(
                "SMS Payload Preview",
                [
                    hframe(
                        "SMS Head",
                        [
                            text_node("SMS Title", "Payload SMS Cadangan (GSM-7)", font_size=12, font_weight=700, fill="#F8FAFC", fill_h=False),
                            text_node("SMS Count", "137 / 160 char", font_size=11, font_weight=700, fill="#86EFAC", font_family=FONT_MONO, fill_h=False),
                        ],
                        main_align="spaceBetween",
                    ),
                    text_node(
                        "SMS Body",
                        "[PVMBG-SIAGA III] G.Lewotobi 14:20WITA. Steril radius 5km & 6km BD-TL. Desa Klatanlo masuk KRB3: segera ke Posko Boru. Pakai masker abu.",
                        font_size=11,
                        font_weight=400,
                        fill="#E2E8F0",
                        font_family=FONT_MONO,
                    ),
                ],
                gap=6,
                padding=12,
                fill="#090D12",
                stroke="#334155",
                radius=8,
            ),
            # Primary Operator CTA (Contrast 5.18:1 #FFFFFF on #C2410C)
            hframe(
                "Operator Broadcast CTA",
                [
                    text_node("CTA Text", "Kirim Siaran Darurat Terverifikasi", font_size=14, font_weight=700, fill="#FFFFFF", fill_h=False)
                ],
                padding=[12, 16, 12, 16],
                fill="#C2410C",
                radius=8,
                sizing_h="fill",
                sizing_v="fixed",
                height=46,
                main_align="center",
            ),
        ],
        gap=12,
        sizing_h="fixed",
        sizing_v="fill",
        width=424,
    )

    workbench = hframe(
        "Operational Workbench",
        [col1, col2, col3],
        gap=20,
        padding=[20, 24, 20, 24],
        sizing_h="fill",
        sizing_v="fill",
        cross_align="min",
    )

    return {
        "type": "frame",
        "name": "01 - Command Center & Agentic Guardrail",
        "x": 0,
        "y": 0,
        "width": 1440,
        "height": 980,
        "props": {
            "layout": "vertical",
            "gap": 0,
            "padding": 0,
            "sizingH": "fixed",
            "sizingV": "fixed",
            "fill": "#0D1117",
            "clip": True,
        },
        "children": [top_bar, alert_strip, workbench],
    }


def build_frame_2():
    """02 - WhatsApp Siaga & Auto-Failover SMS (390 x 980, Mobile Daylight)."""
    wa_header = hframe(
        "WA Top Bar",
        [
            {
                "type": "vector",
                "name": "Back Chevron",
                "width": 10,
                "height": 16,
                "path": "M 8 1 L 2 8 L 8 15",
                "closed": False,
                "props": {"stroke": "#FFFFFF", "strokeWeight": 2, "fill": "none"},
            },
            pill_badge("WA Avatar", "SM", "#0F766E", "#FFFFFF", stroke="#5EEAD4", font_size=12, font_weight=700, pad_h=9, pad_v=7, radius=99),
            vframe(
                "WA Title Group",
                [
                    text_node("WA Name", "SIAGA MAGMA Resmi", font_size=15, font_weight=700, fill="#FFFFFF", line_height="120%", fill_h=False),
                    text_node("WA Sub", "Terhubung API PVMBG Badan Geologi", font_size=11, font_weight=400, fill="#CCFBF1", line_height="120%", fill_h=False),
                ],
                gap=1,
                sizing_h="hug",
            ),
        ],
        gap=10,
        padding=[12, 16, 12, 16],
        fill="#075E54",
        sizing_h="fill",
        sizing_v="fixed",
        height=64,
    )

    # Voice note bar with custom play vector + waveform bars
    vn_wave = {
        "type": "frame",
        "name": "Voice Note Bar",
        "width": 314,
        "height": 44,
        "props": {
            "layout": None,
            "sizingH": "fill",
            "sizingV": "fixed",
            "fill": "#F1F5F9",
            "stroke": "#CBD5E1",
            "strokeWeight": 1,
            "cornerRadius": 8,
        },
        "children": [
            {
                "type": "ellipse",
                "name": "Play Circle",
                "x": 10,
                "y": 8,
                "width": 28,
                "height": 28,
                "props": {"fill": "#0F172A"},
            },
            {
                "type": "vector",
                "name": "Play Triangle",
                "x": 20,
                "y": 15,
                "path": "M 0 0 L 10 7 L 0 14 Z",
                "closed": True,
                "props": {"fill": "#FFFFFF"},
            },
            {
                "type": "vector",
                "name": "Audio Waveform",
                "x": 48,
                "y": 12,
                "path": "M 0 10 L 0 10 M 6 6 L 6 14 M 12 3 L 12 17 M 18 7 L 18 13 M 24 2 L 24 18 M 30 5 L 30 15 M 36 8 L 36 12 M 42 4 L 42 16 M 48 6 L 48 14 M 54 9 L 54 11",
                "closed": False,
                "props": {"stroke": "#475569", "strokeWeight": 2, "strokeCap": "round", "fill": "none"},
            },
            text_node("VN Label", "Audio Bahasa Daerah (0:28)", font_size=11, font_weight=600, fill="#0F172A", fill_h=False, x=116, y=14),
        ],
    }

    alert_bubble = vframe(
        "WA Tier-1 Alert Card",
        [
            hframe(
                "Alert Banner",
                [
                    text_node("Alert Head", "SIAGA LEVEL III : G. LEWOTOBI", font_size=12, font_weight=700, fill="#FFFFFF", fill_h=False),
                    text_node("Alert Time", "14:20", font_size=11, font_weight=600, fill="#FFEDD5", font_family=FONT_MONO, fill_h=False),
                ],
                padding=[8, 12, 8, 12],
                fill="#C2410C",
                radius=8,
                main_align="spaceBetween",
            ),
            text_node(
                "Alert Summary",
                "Bahaya: Awan panas guguran & lontaran batu pijar.\nZona Steril: Radius 5 km & sektoral 6 km Barat Daya - Timur Laut.\nTindakan: Segera ke Posko Boru, pakai masker kain basah atau N95.",
                font_size=13,
                font_weight=400,
                fill="#0F172A",
            ),
            vn_wave,
            hframe(
                "Open Article Action",
                [
                    text_node("Link Text", "Buka Artikel Penjelasan & Peta (18 KB)", font_size=12, font_weight=700, fill="#9A3412", fill_h=False)
                ],
                padding=[10, 12, 10, 12],
                fill="#FFF7ED",
                stroke="#FB923C",
                radius=8,
                sizing_h="fill",
                sizing_v="fixed",
                height=44,
                main_align="center",
            ),
        ],
        gap=10,
        padding=12,
        fill="#FFFFFF",
        stroke="#CBD5E1",
        radius=12,
    )

    shareloc_bubble = hframe(
        "Share Location Row",
        [
            vframe(
                "ShareLoc Bubble",
                [
                    text_node("Loc Title", "Lokasi Saya Dikirim (GPS)", font_size=12, font_weight=700, fill="#065F46", fill_h=False),
                    text_node("Loc Coords", "-8.5621, 122.7483 (Desa Klatanlo)", font_size=11, font_weight=400, fill="#1E293B", font_family=FONT_MONO, fill_h=False),
                ],
                gap=2,
                padding=[9, 12, 9, 12],
                fill="#DCF8C6",
                stroke="#86EFAC",
                radius=10,
                sizing_h="hug",
            )
        ],
        main_align="max",
    )

    geo_reply_bubble = vframe(
        "Geo-KRB Reply Card",
        [
            hframe(
                "KRB Status Pill",
                [
                    text_node("KRB Head", "POSISI ANDA: 4.6 KM BD (ZONA KRB III)", font_size=11, font_weight=700, fill="#991B1B", fill_h=False)
                ],
                padding=[6, 10, 6, 10],
                fill="#FEF2F2",
                stroke="#F87171",
                radius=6,
            ),
            text_node(
                "KRB Action",
                "Lokasi Anda masuk zona sektoral 6 km. Segera evakuasi lewat jalur aman menuju Posko SDK Kemiri / Desa Boru (7.2 km).",
                font_size=13,
                font_weight=600,
                fill="#0F172A",
            ),
        ],
        gap=8,
        padding=12,
        fill="#FFFFFF",
        stroke="#DC2626",
        stroke_weight=1.5,
        radius=12,
    )

    chat_stream = vframe(
        "WA Chat Stream",
        [alert_bubble, shareloc_bubble, geo_reply_bubble],
        gap=12,
        padding=14,
        fill="#ECE5DD",
        sizing_h="fill",
        sizing_v="fill",
    )

    sms_drawer = vframe(
        "Auto-Failover SMS 2G Drawer",
        [
            hframe(
                "SMS Drawer Header",
                [
                    text_node("SMS Header Label", "CADANGAN OTOMATIS: SMS 2G (TANPA INTERNET)", font_size=11, font_weight=700, fill="#FDBA74", fill_h=False),
                    pill_badge("GSM Tag", "GSM-7", "#1E293B", "#94A3B8", font_size=10, pad_h=7, pad_v=2),
                ],
                main_align="spaceBetween",
            ),
            vframe(
                "SMS Bubble Box",
                [
                    text_node(
                        "SMS Content",
                        "[PVMBG-SIAGA III] G.Lewotobi 14:20WITA. Steril radius 5km & 6km BD-TL. Desa Klatanlo masuk KRB3: segera ke Posko Boru. Pakai masker abu.",
                        font_size=12,
                        font_weight=400,
                        fill="#F8FAFC",
                        font_family=FONT_MONO,
                    ),
                ],
                padding=12,
                fill="#1E293B",
                stroke="#334155",
                radius=8,
            ),
            text_node(
                "SMS Footer",
                "137/160 karakter | Terpicu otomatis saat WA gagal terkirim > 120 dtk",
                font_size=11,
                font_weight=400,
                fill="#94A3B8",
            ),
        ],
        gap=8,
        padding=[14, 16, 16, 16],
        fill="#0F172A",
        stroke="#334155",
        sizing_h="fill",
        sizing_v="hug",
    )

    return {
        "type": "frame",
        "name": "02 - WhatsApp Siaga & Auto-Failover SMS",
        "x": 1540,
        "y": 0,
        "width": 390,
        "height": 980,
        "props": {
            "layout": "vertical",
            "gap": 0,
            "padding": 0,
            "sizingH": "fixed",
            "sizingV": "fixed",
            "fill": "#ECE5DD",
            "clip": True,
        },
        "children": [wa_header, chat_stream, sms_drawer],
    }


def build_frame_3():
    """03 - Artikel Bahaya & Panduan Mitigasi (390 x 980, Mobile Web Daylight)."""
    civic_header = hframe(
        "Civic Web Header",
        [
            text_node("Brand", "SIAGA MAGMA", font_size=15, font_weight=700, fill="#0F172A", fill_h=False),
            pill_badge("Lite Badge", "Web Ringan 18 KB", "#F1F5F9", "#334155", stroke="#CBD5E1", font_size=11, font_weight=600, pad_h=8, pad_v=4),
        ],
        padding=[12, 16, 12, 16],
        fill="#FFFFFF",
        stroke="#CBD5E1",
        sizing_h="fill",
        sizing_v="fixed",
        height=54,
        main_align="spaceBetween",
    )

    status_banner = vframe(
        "Official Status Banner",
        [
            text_node("Status Title", "STATUS LEVEL III (SIAGA) - G. LEWOTOBI LAKI-LAKI", font_size=12, font_weight=700, fill="#FFFFFF"),
            text_node("Status Sub", "Terverifikasi Fact-Checker sesuai VAR PVMBG 14:20 WITA", font_size=11, font_weight=400, fill="#FFEDD5"),
        ],
        gap=2,
        padding=[10, 16, 10, 16],
        fill="#C2410C",
    )

    # Custom Vector Hazard Schema Diagram
    hazard_diagram = {
        "type": "frame",
        "name": "Peta Skema Radius Vector",
        "width": 330,
        "height": 146,
        "props": {
            "layout": None,
            "sizingH": "fill",
            "sizingV": "fixed",
            "fill": "#F1F5F9",
            "stroke": "#CBD5E1",
            "strokeWeight": 1,
            "cornerRadius": 8,
            "clip": True,
        },
        "children": [
            # Outer 6 km sectoral zone
            {
                "type": "ellipse",
                "name": "Zona 6 km",
                "x": 100,
                "y": 15,
                "width": 116,
                "height": 116,
                "props": {"fill": "#FFEDD5", "stroke": "#EA580C", "strokeWeight": 1.5, "dashes": [4, 3]},
            },
            # Inner 5 km sterile zone
            {
                "type": "ellipse",
                "name": "Zona 5 km",
                "x": 116,
                "y": 31,
                "width": 84,
                "height": 84,
                "props": {"fill": "#FDBA74", "stroke": "#C2410C", "strokeWeight": 1.5},
            },
            # Volcano triangle
            {
                "type": "polygon",
                "name": "Puncak Kawah",
                "x": 147,
                "y": 62,
                "width": 22,
                "height": 20,
                "props": {"pointCount": 3, "fill": "#9A3412"},
            },
            # Safe post marker
            {
                "type": "ellipse",
                "name": "Titik Posko",
                "x": 24,
                "y": 98,
                "width": 14,
                "height": 14,
                "props": {"fill": "#166534", "stroke": "#FFFFFF", "strokeWeight": 2},
            },
            text_node("Posko Lbl", "Posko Boru (7.2 km)", font_size=10, font_weight=700, fill="#166534", fill_h=False, x=12, y=118),
            text_node("R5 Lbl", "5 km Steril", font_size=10, font_weight=700, fill="#9A3412", fill_h=False, x=230, y=38),
            text_node("R6 Lbl", "6 km BD-TL", font_size=10, font_weight=700, fill="#C2410C", fill_h=False, x=230, y=58),
            text_node("Kawah Lbl", "Kawah Aktif", font_size=10, font_weight=600, fill="#0F172A", fill_h=False, x=230, y=78),
        ],
    }

    article_body = vframe(
        "Article Container",
        [
            text_node(
                "Editorial Headline",
                "Tekanan Magma Meningkat: Mengapa Radius 5-6 Km Harus Dikosongkan Hari Ini",
                font_size=20,
                font_weight=700,
                fill="#0F172A",
                font_family=FONT_SERIF,
                line_height="128%",
            ),
            vframe(
                "Card 1 - Bahasa Awam",
                [
                    text_node("C1 Title", "Apa Arti Laporan Kegempaan PVMBG?", font_size=14, font_weight=700, fill="#0F172A"),
                    text_node(
                        "C1 Body",
                        "Tercatat 8 gempa vulkanik dalam dan getaran tremor menerus. Artinya tekanan magma mendorong ke permukaan dan berpotensi memicu guguran awan panas ke arah Barat Daya dan Timur Laut.",
                        font_size=13,
                        font_weight=400,
                        fill="#334155",
                    ),
                ],
                gap=6,
                padding=14,
                fill="#FFFFFF",
                stroke="#CBD5E1",
                radius=10,
            ),
            vframe(
                "Card 2 - Peta Radius",
                [
                    text_node("C2 Title", "Skema Zona Steril Resmi PVMBG", font_size=14, font_weight=700, fill="#0F172A"),
                    hazard_diagram,
                ],
                gap=8,
                padding=14,
                fill="#FFFFFF",
                stroke="#CBD5E1",
                radius=10,
            ),
            vframe(
                "Card 3 - Mitigasi Segera",
                [
                    text_node("C3 Title", "Panduan Mitigasi Segera", font_size=14, font_weight=700, fill="#0F172A"),
                    text_node(
                        "C3 List",
                        "1. Evakuasi KRB III: Jauhi lereng dan lembah sungai berhulu puncak.\n2. Proteksi Abu: Gunakan masker N95 atau kain basah serta kacamata.\n3. Waspada Lahar Hujan: Hindari bantaran sungai saat hujan di puncak.",
                        font_size=13,
                        font_weight=400,
                        fill="#334155",
                    ),
                ],
                gap=6,
                padding=14,
                fill="#FFFFFF",
                stroke="#CBD5E1",
                radius=10,
            ),
        ],
        gap=12,
        padding=[16, 16, 12, 16],
        sizing_h="fill",
        sizing_v="fill",
    )

    bottom_actions = hframe(
        "Bottom Action Bar",
        [
            hframe(
                "Btn Offline",
                [text_node("Btn Offline Txt", "Simpan Offline", font_size=13, font_weight=700, fill="#0F172A", fill_h=False)],
                padding=[10, 12, 10, 12],
                fill="#FFFFFF",
                stroke="#0F172A",
                radius=8,
                sizing_h="fill",
                sizing_v="fixed",
                height=46,
                main_align="center",
            ),
            hframe(
                "Btn Posko",
                [text_node("Btn Posko Txt", "Rute Posko Terdekat", font_size=13, font_weight=700, fill="#FFFFFF", fill_h=False)],
                padding=[10, 12, 10, 12],
                fill="#C2410C",
                radius=8,
                sizing_h="fill",
                sizing_v="fixed",
                height=46,
                main_align="center",
            ),
        ],
        gap=10,
        padding=[12, 16, 16, 16],
        fill="#FFFFFF",
        stroke="#CBD5E1",
        sizing_h="fill",
        sizing_v="hug",
    )

    return {
        "type": "frame",
        "name": "03 - Artikel Bahaya & Panduan Mitigasi",
        "x": 2010,
        "y": 0,
        "width": 390,
        "height": 980,
        "props": {
            "layout": "vertical",
            "gap": 0,
            "padding": 0,
            "sizingH": "fixed",
            "sizingV": "fixed",
            "fill": "#F8FAFC",
            "clip": True,
        },
        "children": [civic_header, status_banner, article_body, bottom_actions],
    }


def build_frame_4():
    """04 - Registrasi Warga & Cek Zona KRB (390 x 980, Mobile Web Daylight)."""
    header = hframe(
        "Reg Header",
        [
            text_node("Reg Brand", "SIAGA MAGMA", font_size=15, font_weight=700, fill="#0F172A", fill_h=False),
            text_node("Reg Tag", "Layanan Warga", font_size=12, font_weight=600, fill="#475569", fill_h=False),
        ],
        padding=[12, 16, 12, 16],
        fill="#FFFFFF",
        stroke="#CBD5E1",
        sizing_h="fill",
        sizing_v="fixed",
        height=54,
        main_align="spaceBetween",
    )

    hero_block = vframe(
        "Reg Hero",
        [
            text_node(
                "Hero Title",
                "Daftar Notifikasi Siaga Gunung Api Sesuai Desa Anda",
                font_size=21,
                font_weight=700,
                fill="#0F172A",
                line_height="125%",
            ),
            text_node(
                "Hero Sub",
                "Terima peringatan resmi PVMBG dalam bahasa yang mudah dipahami lewat WhatsApp, dengan cadangan SMS otomatis saat sinyal data putus.",
                font_size=13,
                font_weight=400,
                fill="#475569",
            ),
        ],
        gap=8,
        padding=[18, 16, 10, 16],
    )

    form_card = vframe(
        "Form Card",
        [
            # Step 1: GPS & Desa
            vframe(
                "Section Lokasi",
                [
                    text_node("Lbl Lok", "1. Lokasi Desa / Titik Koordinat", font_size=13, font_weight=700, fill="#0F172A"),
                    hframe(
                        "GPS Button",
                        [
                            text_node("GPS Txt", "Deteksi Titik Lokasi Saya (GPS)", font_size=13, font_weight=700, fill="#1D4ED8", fill_h=False)
                        ],
                        padding=[10, 12, 10, 12],
                        fill="#EFF6FF",
                        stroke="#2563EB",
                        radius=8,
                        sizing_h="fill",
                        sizing_v="fixed",
                        height=44,
                        main_align="center",
                    ),
                    vframe(
                        "Selected Village Box",
                        [
                            text_node("Desa Val", "Desa Klatanlo, Kec. Wulanggitang, Flores Timur", font_size=13, font_weight=600, fill="#0F172A")
                        ],
                        padding=[10, 12, 10, 12],
                        fill="#F8FAFC",
                        stroke="#CBD5E1",
                        radius=8,
                    ),
                    vframe(
                        "KRB Readout",
                        [
                            text_node(
                                "KRB Txt",
                                "Status Lokasi: 4.6 km dari kawah (Zona KRB III - Prioritas Utama)",
                                font_size=12,
                                font_weight=700,
                                fill="#9A3412",
                            )
                        ],
                        padding=[10, 12, 10, 12],
                        fill="#FFF7ED",
                        stroke="#FB923C",
                        radius=8,
                    ),
                ],
                gap=8,
            ),
            # Step 2: Phone & SMS Failover
            vframe(
                "Section Nomor HP",
                [
                    text_node("Lbl HP", "2. Nomor HP Aktif (WhatsApp & SMS 2G)", font_size=13, font_weight=700, fill="#0F172A"),
                    hframe(
                        "Phone Input",
                        [
                            text_node("Placeholder HP", "Contoh: 0812-xxxx-xxxx", font_size=14, font_weight=400, fill="#64748B", fill_h=False)
                        ],
                        padding=[10, 12, 10, 12],
                        fill="#FFFFFF",
                        stroke="#94A3B8",
                        radius=8,
                        sizing_h="fill",
                        sizing_v="fixed",
                        height=46,
                    ),
                    hframe(
                        "SMS Toggle Row",
                        [
                            text_node("Toggle Lbl", "Aktifkan SMS 2G Otomatis jika WA gagal", font_size=12, font_weight=600, fill="#0F172A", fill_h=False),
                            pill_badge("Switch On", "AKTIF", "#166534", "#FFFFFF", font_size=10, pad_h=9, pad_v=4, radius=99),
                        ],
                        padding=[10, 12, 10, 12],
                        fill="#F8FAFC",
                        stroke="#CBD5E1",
                        radius=8,
                        main_align="spaceBetween",
                    ),
                ],
                gap=8,
            ),
            # Step 3: Language & Voice Note
            vframe(
                "Section Bahasa",
                [
                    text_node("Lbl Bhs", "3. Bahasa & Aksesibilitas Keluarga", font_size=13, font_weight=700, fill="#0F172A"),
                    hframe(
                        "Lang Tabs",
                        [
                            hframe(
                                "Lang ID",
                                [text_node("ID Txt", "Bahasa Indonesia", font_size=12, font_weight=700, fill="#FFFFFF", fill_h=False)],
                                fill="#0F172A",
                                radius=8,
                                sizing_h="fill",
                                sizing_v="fixed",
                                height=44,
                                main_align="center",
                            ),
                            hframe(
                                "Lang Local",
                                [text_node("Loc Txt", "Bahasa Daerah", font_size=12, font_weight=600, fill="#334155", fill_h=False)],
                                fill="#F1F5F9",
                                stroke="#CBD5E1",
                                radius=8,
                                sizing_h="fill",
                                sizing_v="fixed",
                                height=44,
                                main_align="center",
                            ),
                        ],
                        gap=8,
                    ),
                    hframe(
                        "Voice Note Opt",
                        [
                            pill_badge("Check", "YA", "#166534", "#FFFFFF", font_size=10, pad_h=6, pad_v=3, radius=4),
                            text_node("VN Opt Txt", "Sertakan Pesan Suara (Voice Note) untuk Lansia", font_size=12, font_weight=600, fill="#0F172A", fill_h=True),
                        ],
                        gap=8,
                        padding=[10, 12, 10, 12],
                        fill="#F8FAFC",
                        stroke="#CBD5E1",
                        radius=8,
                    ),
                ],
                gap=8,
            ),
            # Submit CTA
            hframe(
                "Submit CTA",
                [
                    text_node("Submit Txt", "Aktifkan Peringatan Dini Sekarang", font_size=14, font_weight=700, fill="#FFFFFF", fill_h=False)
                ],
                padding=[12, 16, 12, 16],
                fill="#C2410C",
                radius=8,
                sizing_h="fill",
                sizing_v="fixed",
                height=48,
                main_align="center",
            ),
        ],
        gap=16,
        padding=16,
        fill="#FFFFFF",
        stroke="#CBD5E1",
        radius=12,
    )

    body_wrap = vframe(
        "Reg Body",
        [
            form_card,
            text_node(
                "Privacy Note",
                "Sumber data mengacu pada API resmi MAGMA Indonesia (PVMBG, Badan Geologi, Kementerian ESDM). Nomor telepon hanya digunakan untuk peringatan kebencanaan.",
                font_size=11,
                font_weight=400,
                fill="#475569",
            ),
        ],
        gap=12,
        padding=[8, 16, 16, 16],
        sizing_h="fill",
        sizing_v="fill",
    )

    return {
        "type": "frame",
        "name": "04 - Registrasi Warga & Cek Zona KRB",
        "x": 2480,
        "y": 0,
        "width": 390,
        "height": 980,
        "props": {
            "layout": "vertical",
            "gap": 0,
            "padding": 0,
            "sizingH": "fixed",
            "sizingV": "fixed",
            "fill": "#F8FAFC",
            "clip": True,
        },
        "children": [header, hero_block, body_wrap],
    }


def build_design_system_page():
    """Page 2: 02 - Design System & Komponen PVMBG."""
    def pvbmg_component(name, title, subtitle, bg, fg, stroke):
        return {
            "type": "component",
            "name": name,
            "props": {
                "layout": "vertical",
                "gap": 4,
                "padding": [12, 16, 12, 16],
                "sizingH": "fill",
                "sizingV": "hug",
                "fill": bg,
                "stroke": stroke,
                "strokeWeight": 1.5,
                "cornerRadius": 10,
            },
            "children": [
                text_node(f"{name} Title", title, font_size=14, font_weight=700, fill=fg),
                text_node(f"{name} Sub", subtitle, font_size=12, font_weight=400, fill=fg),
            ],
        }

    def swatch_card(name, hex_code, desc, bg, fg, stroke):
        return vframe(
            name,
            [
                text_node("Sw Title", name, font_size=13, font_weight=700, fill=fg),
                text_node("Sw Hex", hex_code, font_size=12, font_weight=700, fill=fg, font_family=FONT_MONO),
                text_node("Sw Desc", desc, font_size=11, font_weight=400, fill=fg),
            ],
            gap=4,
            padding=14,
            fill=bg,
            stroke=stroke,
            radius=10,
            sizing_h="fill",
        )

    return {
        "type": "frame",
        "name": "Design System & Komponen PVMBG",
        "x": 0,
        "y": 0,
        "width": 1200,
        "height": 740,
        "props": {
            "layout": "vertical",
            "gap": 24,
            "padding": 32,
            "sizingH": "fixed",
            "sizingV": "fixed",
            "fill": "#0D1117",
            "stroke": "#263040",
            "strokeWeight": 1,
            "cornerRadius": 12,
        },
        "children": [
            vframe(
                "DS Header",
                [
                    text_node("DS Title", "SIAGA MAGMA : Design System & Komponen Resmi PVMBG", font_size=22, font_weight=700, fill="#F8FAFC"),
                    text_node(
                        "DS Sub",
                        "Token warna 4 tingkat gunung api, tema ganda (Dark Tactical Operator & High-Contrast Daylight Warga), serta tipografi deterministik.",
                        font_size=13,
                        font_weight=400,
                        fill="#94A3B8",
                    ),
                ],
                gap=4,
            ),
            vframe(
                "DS Components Section",
                [
                    text_node("Sec 1", "1. Komponen Status Aktivitas Gunung Api (PVMBG 4-Level)", font_size=14, font_weight=700, fill="#E2E8F0"),
                    hframe(
                        "Level Components Row",
                        [
                            pvbmg_component("Badge/Level-1-Normal", "LEVEL I (NORMAL)", "Aktivitas dasar, pemantauan rutin", "#DCFCE7", "#166534", "#86EFAC"),
                            pvbmg_component("Badge/Level-2-Waspada", "LEVEL II (WASPADA)", "Peningkatan aktivitas seismik & visual", "#FEF9C3", "#854D0E", "#FDE047"),
                            pvbmg_component("Badge/Level-3-Siaga", "LEVEL III (SIAGA)", "Potensi erupsi, steril radius KRB III", "#FFEDD5", "#9A3412", "#FB923C"),
                            pvbmg_component("Badge/Level-4-Awas", "LEVEL IV (AWAS)", "Erupsi berlangsung / ancaman kritis", "#FEF2F2", "#991B1B", "#F87171"),
                        ],
                        gap=14,
                    ),
                ],
                gap=10,
            ),
            vframe(
                "DS Surfaces Section",
                [
                    text_node("Sec 2", "2. Permukaan Tema Ganda & Aksesibilitas Kontras (WCAG AA)", font_size=14, font_weight=700, fill="#E2E8F0"),
                    hframe(
                        "Surface Row",
                        [
                            swatch_card("Operator Dark Base", "#0D1117 / #151B24", "Ruang kendali BPBD 24 jam (kontras teks #F1F5F9 > 14:1)", "#151B24", "#F1F5F9", "#263040"),
                            swatch_card("Citizen Daylight Base", "#F8FAFC / #FFFFFF", "Layar HP warga di luar ruangan (kontras teks #0F172A > 15:1)", "#FFFFFF", "#0F172A", "#CBD5E1"),
                            swatch_card("CTA Siaga Solid", "#C2410C + #FFFFFF", "Tombol & banner darurat teruji WCAG AA (5.18:1)", "#C2410C", "#FFFFFF", "#EA580C"),
                            swatch_card("SMS Failover Drawer", "#0F172A + #FDBA74", "Mode darurat 2G saat sinyal internet mati", "#0F172A", "#FDBA74", "#334155"),
                        ],
                        gap=14,
                    ),
                ],
                gap=10,
            ),
            vframe(
                "DS Typography Section",
                [
                    text_node("Sec 3", "3. Tipografi Bawaan FigCraft (Deterministik Lintas Perangkat)", font_size=14, font_weight=700, fill="#E2E8F0"),
                    hframe(
                        "Type Row",
                        [
                            vframe(
                                "Type Sans",
                                [
                                    text_node("T1", "Open Sans (UI & Peringatan)", font_size=16, font_weight=700, fill="#F8FAFC"),
                                    text_node("T1d", "Keterbacaan cepat untuk pesan WhatsApp dan dashboard BPBD.", font_size=12, font_weight=400, fill="#94A3B8"),
                                ],
                                gap=4,
                                padding=14,
                                fill="#151B24",
                                stroke="#263040",
                                radius=10,
                                sizing_h="fill",
                            ),
                            vframe(
                                "Type Serif",
                                [
                                    text_node("T2", "Merriweather (Judul Artikel)", font_size=16, font_weight=700, fill="#F8FAFC", font_family=FONT_SERIF),
                                    text_node("T2d", "Memberi nada buletin resmi yang tenang dan informatif pada Lapis-2.", font_size=12, font_weight=400, fill="#94A3B8"),
                                ],
                                gap=4,
                                padding=14,
                                fill="#151B24",
                                stroke="#263040",
                                radius=10,
                                sizing_h="fill",
                            ),
                            vframe(
                                "Type Mono",
                                [
                                    text_node("T3", "Liberation Mono (Payload & GSM-7)", font_size=14, font_weight=700, fill="#FDBA74", font_family=FONT_MONO),
                                    text_node("T3d", "Koordinat -8.5389, 122.7750 | 137/160 char SMS", font_size=12, font_weight=400, fill="#94A3B8", font_family=FONT_MONO),
                                ],
                                gap=4,
                                padding=14,
                                fill="#151B24",
                                stroke="#263040",
                                radius=10,
                                sizing_h="fill",
                            ),
                        ],
                        gap=14,
                    ),
                ],
                gap=10,
            ),
        ],
    }


def build_commands():
    cmds = [
        {"command": "page.rename", "params": {"name": "01 - Alur Produk Hackathon ESDM"}},
        {"command": "page.setBackground", "params": {"color": "#11161D"}},
        {"command": "variable.createCollection", "params": {"name": "PVMBG Tokens", "modes": ["Default"]}},
        {"command": "variable.create", "params": {"collection": "PVMBG Tokens", "name": "status/level-1-normal", "type": "color", "value": "#166534"}},
        {"command": "variable.create", "params": {"collection": "PVMBG Tokens", "name": "status/level-2-waspada", "type": "color", "value": "#854D0E"}},
        {"command": "variable.create", "params": {"collection": "PVMBG Tokens", "name": "status/level-3-siaga", "type": "color", "value": "#C2410C"}},
        {"command": "variable.create", "params": {"collection": "PVMBG Tokens", "name": "status/level-4-awas", "type": "color", "value": "#B91C1C"}},
        {"command": "variable.create", "params": {"collection": "PVMBG Tokens", "name": "surface/operator-bg", "type": "color", "value": "#0D1117"}},
        {"command": "variable.create", "params": {"collection": "PVMBG Tokens", "name": "surface/operator-card", "type": "color", "value": "#151B24"}},
        {"command": "variable.create", "params": {"collection": "PVMBG Tokens", "name": "surface/citizen-bg", "type": "color", "value": "#F8FAFC"}},
        {"command": "variable.create", "params": {"collection": "PVMBG Tokens", "name": "surface/citizen-card", "type": "color", "value": "#FFFFFF"}},
        {"command": "variable.create", "params": {"collection": "PVMBG Tokens", "name": "cta/siaga-solid", "type": "color", "value": "#C2410C"}},
        {"command": "node.create", "params": build_frame_1()},
        {"command": "node.create", "params": build_frame_2()},
        {"command": "node.create", "params": build_frame_3()},
        {"command": "node.create", "params": build_frame_4()},
        {"command": "page.add", "params": {"name": "02 - Design System & Komponen PVMBG"}},
        {"command": "page.setBackground", "params": {"color": "#11161D"}},
        {"command": "node.create", "params": build_design_system_page()},
        {"command": "page.select", "params": {"index": 0}},
        {"command": "page.setOpening", "params": {}},
    ]
    assert_clean_copy(cmds)
    return cmds


def main():
    SCRIPTS_DIR.mkdir(parents=True, exist_ok=True)
    EXPORTS_DIR.mkdir(parents=True, exist_ok=True)
    FRAMES_DIR.mkdir(parents=True, exist_ok=True)

    cmds = build_commands()
    COMMANDS_JSON.write_text(json.dumps(cmds, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Wrote {len(cmds)} commands to {COMMANDS_JSON}")

    run_cmd = [
        FIGCRAFT_CLI,
        "run",
        "--strict",
        "--no-system-fonts",
        "--automation-read-root",
        str(OUT_DIR),
        "--automation-write-root",
        str(OUT_DIR),
        "--out",
        str(FIGCRAFT_FILE),
        str(COMMANDS_JSON),
    ]
    res = subprocess.run(run_cmd, capture_output=True, text=True, encoding="utf-8")
    if res.returncode != 0:
        print("STDOUT:\n", res.stdout)
        print("STDERR:\n", res.stderr, file=sys.stderr)
        sys.exit(res.returncode)
    print(f"Successfully generated {FIGCRAFT_FILE}")


if __name__ == "__main__":
    main()
