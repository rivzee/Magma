import json
import math
import os
import subprocess
import wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import imageio
import imageio_ffmpeg

BASE = r"d:\Magma\video"
FRAMES_DIR = os.path.join(BASE, "frames_v2")
AUDIO_DIR = os.path.join(BASE, "audio_v2")
KF_DIR = os.path.join(BASE, "keyframes_v2")
os.makedirs(KF_DIR, exist_ok=True)

OUT_SILENT = os.path.join(BASE, "siaga-magma-interaktif-silent.mp4")
OUT_MASTER_WAV = os.path.join(AUDIO_DIR, "master_mix.wav")
OUT_FINAL = os.path.join(BASE, "siaga-magma-interaktif-1080p.mp4")
LOGO_PATH = r"d:\Magma\assets\logo-magma-indonesia.png"

W, H = 1920, 1080
FPS = 30
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()

# Load timeline
with open(os.path.join(AUDIO_DIR, "timeline.json"), encoding="utf-8") as f:
    TL = json.load(f)
TOTAL_DUR = TL["total_dur"]
SCENES = {s["id"]: s for s in TL["scenes"]}
ALL_SUBS = []
for s in TL["scenes"]:
    ALL_SUBS.extend(s["subs"])

# Fonts (Windows standard Segoe UI / Arial fallback)
def load_font(size, bold=False):
    candidates = (
        [r"C:\Windows\Fonts\segoeuib.ttf", r"C:\Windows\Fonts\arialbd.ttf"]
        if bold
        else [r"C:\Windows\Fonts\segoeui.ttf", r"C:\Windows\Fonts\arial.ttf"]
    )
    for p in candidates:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()

F_SUB = load_font(25, bold=True)
F_PILL = load_font(18, bold=True)
F_H1 = load_font(64, bold=True)
F_H2 = load_font(34, bold=True)
F_BODY = load_font(24, bold=False)
F_BODY_B = load_font(24, bold=True)
F_SMALL = load_font(19, bold=False)
F_TAG = load_font(16, bold=True)

# Easing helpers
def clamp01(x):
    return 0.0 if x < 0.0 else (1.0 if x > 1.0 else x)

def ease_out_cubic(x):
    x = clamp01(x)
    return 1.0 - (1.0 - x) ** 3

def ease_in_out(x):
    x = clamp01(x)
    return 3 * x * x - 2 * x * x * x

def ease_back_out(x):
    x = clamp01(x)
    c1 = 1.70158
    c3 = c1 + 1.0
    return 1.0 + c3 * ((x - 1.0) ** 3) + c1 * ((x - 1.0) ** 2)

# Pre-create clean static background (Civic Dark Slate studio backdrop)
def make_backdrop():
    y = np.linspace(0, 1, H)[:, None]
    x = np.linspace(0, 1, W)[None, :]
    r = (11 + 10 * y + 6 * (1 - x)).astype(np.uint8)
    g = (18 + 16 * y + 8 * (1 - x)).astype(np.uint8)
    b = (32 + 24 * y + 14 * (1 - x)).astype(np.uint8)
    arr = np.stack([r, g, b], axis=-1)
    img = Image.fromarray(arr, "RGB").convert("RGBA")
    # Subtle top warm volcanic glow
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse([W // 2 - 520, -260, W // 2 + 520, 340], fill=(244, 140, 86, 26))
    gd.ellipse([140, H - 320, 740, H + 260], fill=(70, 181, 56, 18))
    glow = glow.filter(ImageFilter.GaussianBlur(70))
    return Image.alpha_composite(img, glow).convert("RGB")

BACKDROP = make_backdrop()

# Rounded rect mask + cached drop shadow helper
def round_corners(im, radius):
    im = im.convert("RGBA")
    mask = Image.new("L", im.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, im.width - 1, im.height - 1], radius=radius, fill=255)
    out = Image.new("RGBA", im.size, (0, 0, 0, 0))
    out.paste(im, (0, 0), mask)
    return out

def make_shadow(w, h, radius, blur=24, alpha=110):
    pad = blur * 2
    sh = Image.new("RGBA", (w + pad * 2, h + pad * 2), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([pad, pad, pad + w, pad + h], radius=radius, fill=(0, 0, 0, alpha))
    return sh.filter(ImageFilter.GaussianBlur(blur)), pad

# Load & pre-scale FigCraft frames
def load_rgba(name):
    return Image.open(os.path.join(FRAMES_DIR, name)).convert("RGBA")

# Desktop viewport: 1280 x 888 (exact 1440:1000 ratio!) placed at (320, 62) -> bottom at 950 (clears subtitle at 972!)
DESK_W, DESK_H = 1280, 888
DESK_X, DESK_Y = (W - DESK_W) // 2, 62

f01 = round_corners(load_rgba("01_command_center.png").resize((DESK_W, DESK_H), Image.LANCZOS), 14)
f01b = round_corners(load_rgba("01b_distribusi.png").resize((DESK_W, DESK_H), Image.LANCZOS), 14)
f01c = round_corners(load_rgba("01c_peta_krb.png").resize((DESK_W, DESK_H), Image.LANCZOS), 14)
DESK_SHADOW, DESK_PAD = make_shadow(DESK_W, DESK_H, 14, blur=22, alpha=115)

# Mobile viewport: 344 x 882 (exact 390:1000 ratio!) inside crisp phone bezel
MOB_W, MOB_H = 344, 882
MOB_X, MOB_Y = 1140, 66
f02 = round_corners(load_rgba("02_whatsapp.png").resize((MOB_W, MOB_H), Image.LANCZOS), 28)
f03 = round_corners(load_rgba("03_artikel.png").resize((MOB_W, MOB_H), Image.LANCZOS), 28)
f04 = round_corners(load_rgba("04_registrasi.png").resize((MOB_W, MOB_H), Image.LANCZOS), 28)
MOB_SHADOW, MOB_PAD = make_shadow(MOB_W + 16, MOB_H + 16, 36, blur=22, alpha=125)

# Build real scrollable content strip for Phone 03 (Artikel)
# In 03_artikel (390x1000 -> 344x882):
#   Sticky top header + status banner: y = 0..112 (scaled: 0..99)
#   Scrollable Article Container: y = 99..816 (height = 717)
#   Sticky bottom action bar: y = 816..882
f03_raw = load_rgba("03_artikel.png").resize((MOB_W, MOB_H), Image.LANCZOS)
f03_top = f03_raw.crop((0, 0, MOB_W, 102))
f03_bot = f03_raw.crop((0, 816, MOB_W, MOB_H))
f03_mid_top = f03_raw.crop((0, 102, MOB_W, 816))

c5_img = load_rgba("card5_checklist.png")
c6_img = load_rgba("card6_riwayat.png")
card_w = MOB_W - 28  # 14px side padding inside 344px phone
c5_h = int(c5_img.height * (card_w / c5_img.width))
c6_h = int(c6_img.height * (card_w / c6_img.width))
c5_res = c5_img.resize((card_w, c5_h), Image.LANCZOS)
c6_res = c6_img.resize((card_w, c6_h), Image.LANCZOS)

SCROLL_EXTRA = c5_h + c6_h + 36
f03_tall = Image.new("RGBA", (MOB_W, f03_mid_top.height + SCROLL_EXTRA), (248, 250, 252, 255))
f03_tall.paste(f03_mid_top, (0, 0))
f03_tall.paste(c5_res, (14, f03_mid_top.height + 8), c5_res)
f03_tall.paste(c6_res, (14, f03_mid_top.height + 20 + c5_h), c6_res)

def render_f03_scrolled(scroll_frac):
    max_off = SCROLL_EXTRA
    off = int(clamp01(scroll_frac) * max_off)
    composed = Image.new("RGBA", (MOB_W, MOB_H), (248, 250, 252, 255))
    composed.paste(f03_tall.crop((0, off, MOB_W, off + 714)), (0, 102))
    composed.paste(f03_top, (0, 0))
    composed.paste(f03_bot, (0, 816))
    # Subtle scrollbar indicator on right edge while scrolling
    if 0.01 < scroll_frac < 0.99:
        cd = ImageDraw.Draw(composed)
        bar_h = 140
        bar_y = 112 + int(scroll_frac * (694 - bar_h))
        cd.rounded_rectangle([MOB_W - 7, bar_y, MOB_W - 3, bar_y + bar_h], radius=2, fill=(100, 116, 139, 170))
    return round_corners(composed, 28)

# Overlays
ov_sms = round_corners(load_rgba("ov_sms.png").resize((520, 275), Image.LANCZOS), 14)
ov_off = round_corners(load_rgba("ov_offline.png").resize((306, 216), Image.LANCZOS), 14)

# Page 2 Design System (crop nicely to the vivid 4-level BPPTKG cards + header!)
p2_full = load_rgba("p2_design_system.png")
# Crop the top half containing title + 4 bold BPPTKG cards
p2_crop = p2_full.crop((0, 0, p2_full.width, int(p2_full.height * 0.42)))
p2_w = 1320
p2_h = int(p2_crop.height * (p2_w / p2_crop.width))
p2_banner = round_corners(p2_crop.resize((p2_w, p2_h), Image.LANCZOS), 16)
P2_SHADOW, P2_PAD = make_shadow(p2_w, p2_h, 16, blur=20, alpha=110)

logo_img = Image.open(LOGO_PATH).convert("RGBA").resize((132, 132), Image.LANCZOS)

# Drawing primitives
def paste_rgba(canvas, im, x, y):
    canvas.paste(im, (int(x), int(y)), im)

def draw_top_badge(canvas, text, accent=(244, 140, 86)):
    ov = Image.new("RGBA", (W, 56), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    bbox = d.textbbox((0, 0), text, font=F_PILL)
    tw = bbox[2] - bbox[0]
    pw = tw + 44
    px = (W - pw) // 2
    d.rounded_rectangle([px, 12, px + pw, 48], radius=18, fill=(15, 23, 42, 225), outline=accent + (220,), width=2)
    d.ellipse([px + 14, 25, px + 24, 35], fill=accent + (255,))
    d.text((px + 32, 19), text, font=F_PILL, fill=(248, 250, 252, 255))
    paste_rgba(canvas, ov, 0, 0)

def draw_highlight_box(canvas, rect, color, alpha=210, width=4, pulse=0.0):
    x1, y1, x2, y2 = rect
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    pad = int(pulse * 6)
    d.rounded_rectangle([x1 - pad, y1 - pad, x2 + pad, y2 + pad], radius=12, fill=color + (28,), outline=color + (alpha,), width=width)
    paste_rgba(canvas, ov, 0, 0)

def draw_cursor(canvas, cx, cy, click_prog=None, is_touch=False):
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    cx, cy = int(cx), int(cy)
    # Click ripple ring
    if click_prog is not None and 0.0 <= click_prog <= 1.0:
        r = int(10 + 42 * ease_out_cubic(click_prog))
        a = int(230 * (1.0 - click_prog))
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(244, 140, 86, a), width=4)
        r2 = int(6 + 22 * ease_out_cubic(click_prog))
        d.ellipse([cx - r2, cy - r2, cx + r2, cy + r2], fill=(244, 140, 86, int(a * 0.35)))
    if is_touch:
        # Touch tap dot
        r = 16 if (click_prog is not None and click_prog < 0.3) else 19
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(255, 255, 255, 200), outline=(15, 23, 42, 240), width=3)
        d.ellipse([cx - 6, cy - 6, cx + 6, cy + 6], fill=(244, 140, 86, 255))
    else:
        # Crisp desktop arrow cursor
        pts = [(cx, cy), (cx, cy + 28), (cx + 8, cy + 22), (cx + 14, cy + 34), (cx + 19, cy + 31), (cx + 13, cy + 20), (cx + 22, cy + 19)]
        # Shadow
        spts = [(x + 2, y + 3) for x, y in pts]
        d.polygon(spts, fill=(0, 0, 0, 110))
        d.polygon(pts, fill=(15, 23, 42, 255), outline=(255, 255, 255, 255))
    paste_rgba(canvas, ov, 0, 0)

def draw_radar_pulse(canvas, cx, cy, t, color, max_r=64):
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    for phase in (0.0, 0.5):
        p = (t * 0.65 + phase) % 1.0
        r = int(10 + max_r * p)
        a = int(210 * (1.0 - p))
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=color + (a,), width=3)
    paste_rgba(canvas, ov, 0, 0)

def draw_phone_bezel(canvas, phone_im, x, y):
    # Shadow
    paste_rgba(canvas, MOB_SHADOW, x - 8 - MOB_PAD, y - 8 - MOB_PAD + 10)
    # Dark aluminum bezel
    ov = Image.new("RGBA", (MOB_W + 16, MOB_H + 16), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    d.rounded_rectangle([0, 0, MOB_W + 15, MOB_H + 15], radius=34, fill=(15, 23, 42, 255), outline=(71, 85, 105, 255), width=3)
    paste_rgba(canvas, ov, x - 8, y - 8)
    paste_rgba(canvas, phone_im, x, y)

def wrap_text(draw, text, font, max_w):
    words = text.split()
    lines, cur = [], ""
    for w in words:
        test = (cur + " " + w).strip()
        if draw.textbbox((0, 0), test, font=font)[2] <= max_w:
            cur = test
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines

def draw_subtitle(canvas, t):
    active = None
    for sub in ALL_SUBS:
        if sub["start"] <= t <= sub["end"] + 0.12:
            active = sub["text"]
            break
    if not active:
        return
    ov = Image.new("RGBA", (W, 130), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    lines = wrap_text(d, active, F_SUB, 1420)
    line_h = 34
    box_h = len(lines) * line_h + 24
    max_tw = max(d.textbbox((0, 0), ln, font=F_SUB)[2] for ln in lines)
    box_w = min(1480, max_tw + 56)
    bx = (W - box_w) // 2
    by = 114 - box_h
    d.rounded_rectangle([bx, by, bx + box_w, by + box_h], radius=14, fill=(10, 15, 28, 228), outline=(255, 255, 255, 45), width=1)
    for i, ln in enumerate(lines):
        tw = d.textbbox((0, 0), ln, font=F_SUB)[2]
        d.text(((W - tw) // 2, by + 11 + i * line_h), ln, font=F_SUB, fill=(248, 250, 252, 255))
    paste_rgba(canvas, ov, 0, H - 130)

def draw_progress_bar(canvas, t):
    frac = clamp01(t / TOTAL_DUR)
    d = ImageDraw.Draw(canvas)
    d.rectangle([0, H - 5, W, H], fill=(30, 41, 59))
    d.rectangle([0, H - 5, int(W * frac), H], fill=(244, 140, 86))

def draw_left_callout(canvas, step_tag, title, bullets, accent=(244, 140, 86), alpha_frac=1.0):
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    x0, y0 = 140, 210
    card_w = 880
    # Tag pill
    d.rounded_rectangle([x0, y0, x0 + 340, y0 + 40], radius=20, fill=accent + (40,), outline=accent + (230,), width=2)
    d.text((x0 + 20, y0 + 8), step_tag, font=F_PILL, fill=(255, 255, 255, 255))
    # Title
    t_lines = wrap_text(d, title, F_H2, card_w)
    ty = y0 + 64
    for ln in t_lines:
        d.text((x0, ty), ln, font=F_H2, fill=(248, 250, 252, 255))
        ty += 46
    # Bullets
    by = ty + 24
    for b_head, b_desc in bullets:
        d.rounded_rectangle([x0, by, x0 + card_w, by + 98], radius=14, fill=(15, 23, 42, 210), outline=(51, 65, 85, 220), width=1)
        d.rounded_rectangle([x0 + 16, by + 22, x0 + 24, by + 76], radius=4, fill=accent + (255,))
        d.text((x0 + 40, by + 18), b_head, font=F_BODY_B, fill=(248, 250, 252, 255))
        d.text((x0 + 40, by + 52), b_desc, font=F_SMALL, fill=(203, 213, 225, 255))
        by += 116
    if alpha_frac < 1.0:
        a = ov.split()[3].point(lambda p: int(p * alpha_frac))
        ov.putalpha(a)
    paste_rgba(canvas, ov, 0, 0)

# Map FigCraft desktop (1440x1000) coords to 1920x1080 screen coords
def dpt(fx, fy):
    return DESK_X + fx * (DESK_W / 1440.0), DESK_Y + fy * (DESK_H / 1000.0)

def drect(x1, y1, x2, y2):
    p1 = dpt(x1, y1)
    p2 = dpt(x2, y2)
    return (int(p1[0]), int(p1[1]), int(p2[0]), int(p2[1]))

# Map FigCraft mobile (390x1000) coords to phone screen coords
def mpt(fx, fy, mx=MOB_X, my=MOB_Y):
    return mx + fx * (MOB_W / 390.0), my + fy * (MOB_H / 1000.0)

# Exact SFX event list (computed from timeline.json!)
s1 = SCENES["s1_intro"]
s2 = SCENES["s2_command"]
s3 = SCENES["s3_distribusi"]
s4 = SCENES["s4_peta"]
s5 = SCENES["s5_mobile_flow"]
s6 = SCENES["s6_registrasi"]
s7 = SCENES["s7_outro"]

T_S2_CLICK_TAB = s2["end"] - 0.55         # Click "Distribusi WA & SMS"
T_S3_CLICK_SMS = s3["start"] + 4.8        # Click "Kirim Ulang Gagal SMS"
T_S3_CHIME_OV  = T_S3_CLICK_SMS + 0.14    # Overlay SMS 2G pops in
T_S3_CLICK_MAP = s3["end"] - 0.55         # Click "Peta Zona KRB"
T_S5_WA_PING   = s5["start"] + 0.35       # WhatsApp alert arrives
T_S5_TAP_ART   = s5["start"] + 4.35       # Tap "Baca Artikel Bahaya & Mitigasi"
T_S5_TAP_OFF   = s5["end"] - 2.35         # Tap "Simpan Offline"
T_S5_CHIME_OFF = T_S5_TAP_OFF + 0.14      # Overlay Artikel Offline pops in
T_S6_PING_GPS  = s6["start"] + 1.2        # GPS KRB III detected ping

SFX_EVENTS = [
    (T_S2_CLICK_TAB, "sfx_click.wav", 0.65),
    (T_S3_CLICK_SMS, "sfx_click.wav", 0.65),
    (T_S3_CHIME_OV,  "sfx_chime.wav", 0.45),
    (T_S3_CLICK_MAP, "sfx_click.wav", 0.65),
    (T_S5_WA_PING,   "sfx_ping.wav",  0.50),
    (T_S5_TAP_ART,   "sfx_click.wav", 0.65),
    (T_S5_TAP_OFF,   "sfx_click.wav", 0.65),
    (T_S5_CHIME_OFF, "sfx_chime.wav", 0.45),
    (T_S6_PING_GPS,  "sfx_ping.wav",  0.42),
]

# Render a single frame at time t
def render_frame(t):
    canvas = BACKDROP.copy()

    # ------------------------------------------------------------------
    # SCENE 1: INTRO (Logo MAGMA + Title + BPPTKG 4-Level Color Ribbon)
    # ------------------------------------------------------------------
    if t < s1["end"]:
        lt = t - s1["start"]
        p_in = ease_out_cubic(lt / 0.8)
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)

        # Official MAGMA logo
        ly = int(175 + (1 - p_in) * 24)
        ov.paste(logo_img, ((W - 132) // 2, ly), logo_img)

        # Pill badge
        tag = "HACKATHON KEMENTERIAN ESDM  |  BADAN GEOLOGI PVMBG"
        tw = d.textbbox((0, 0), tag, font=F_PILL)[2]
        tx = (W - tw - 44) // 2
        d.rounded_rectangle([tx, 338, tx + tw + 44, 376], radius=19, fill=(244, 140, 86, 36), outline=(244, 140, 86, 220), width=2)
        d.text((tx + 22, 345), tag, font=F_PILL, fill=(254, 215, 170, 255))

        # Main Title
        title = "SIAGA MAGMA"
        ttw = d.textbbox((0, 0), title, font=F_H1)[2]
        d.text(((W - ttw) // 2, 405), title, font=F_H1, fill=(255, 255, 255, 255))

        sub = "Notifikasi Siaga Gunung Api Berbasis Agentic AI & Auto-Failover SMS 2G"
        stw = d.textbbox((0, 0), sub, font=F_H2)[2]
        d.text(((W - stw) // 2, 495), sub, font=F_H2, fill=(203, 213, 225, 255))

        # Animated 4-level BPPTKG solid color pills
        levels = [
            ("I", "NORMAL", (70, 181, 56), (15, 23, 42)),
            ("II", "WASPADA", (250, 204, 21), (15, 23, 42)),
            ("III", "SIAGA", (244, 140, 86), (15, 23, 42)),
            ("IV", "AWAS", (220, 38, 38), (255, 255, 255)),
        ]
        bw, bh, gap = 230, 74, 24
        sx = (W - (4 * bw + 3 * gap)) // 2
        for i, (rom, lbl, bg, fg) in enumerate(levels):
            lp = ease_back_out((lt - 0.35 - i * 0.14) / 0.5)
            if lp <= 0:
                continue
            bx = sx + i * (bw + gap)
            by = int(595 + (1 - min(1.0, lp)) * 30)
            d.rounded_rectangle([bx, by, bx + bw, by + bh], radius=14, fill=bg + (255,))
            d.ellipse([bx + 16, by + 17, bx + 56, by + 57], fill=(15, 23, 42, 70), outline=(255, 255, 255, 255), width=3)
            rw = d.textbbox((0, 0), rom, font=F_PILL)[2]
            d.text((bx + 36 - rw // 2, by + 26), rom, font=F_PILL, fill=(255, 255, 255, 255))
            d.text((bx + 70, by + 24), f"LEVEL {rom} {lbl}", font=F_PILL, fill=fg + (255,))

        # 3 capability chips
        chips = ["API Resmi MAGMA Indonesia", "3-Stage Agentic Guardrail", "WhatsApp + SMS 2G Failover"]
        cw, cg = 340, 24
        csx = (W - (3 * cw + 2 * cg)) // 2
        for i, ch in enumerate(chips):
            cx = csx + i * (cw + cg)
            d.rounded_rectangle([cx, 718, cx + cw, 772], radius=12, fill=(15, 23, 42, 200), outline=(71, 85, 105, 200), width=1)
            ctw = d.textbbox((0, 0), ch, font=F_SMALL)[2]
            d.text((cx + (cw - ctw) // 2, 732), ch, font=F_SMALL, fill=(226, 232, 240, 255))

        paste_rgba(canvas, ov, 0, 0)

    # ------------------------------------------------------------------
    # SCENE 2: 01 COMMAND CENTER + AGENT STEP HIGHLIGHTS + CURSOR CLICK
    # ------------------------------------------------------------------
    elif t < s2["end"]:
        lt = t - s2["start"]
        draw_top_badge(canvas, "01  |  COMMAND CENTER BPBD & PIPELINE AGENTIC AI", (244, 140, 86))
        paste_rgba(canvas, DESK_SHADOW, DESK_X - DESK_PAD, DESK_Y - DESK_PAD + 10)
        paste_rgba(canvas, f01, DESK_X, DESK_Y)

        # Sequential pulsing highlights across API VAR -> Agent 1 -> Agent 2 -> Fact-Checker
        pulse = 0.5 + 0.5 * math.sin(lt * 5.0)
        if 0.6 <= lt < 3.4:
            draw_highlight_box(canvas, drect(20, 128, 396, 480), (244, 140, 86), pulse=pulse)
        elif 3.4 <= lt < 5.6:
            draw_highlight_box(canvas, drect(408, 162, 962, 424), (59, 130, 246), pulse=pulse)
        elif 5.6 <= lt < 10.6:
            draw_highlight_box(canvas, drect(408, 464, 962, 756), (70, 181, 56), pulse=pulse)

        # Interactive cursor glides to "Distribusi WA & SMS" tab (x=675, y=38 in 1440x1000) & clicks!
        if t >= T_S2_CLICK_TAB - 1.25:
            p_move = ease_in_out((t - (T_S2_CLICK_TAB - 1.25)) / 1.1)
            sx0, sy0 = dpt(760, 560)
            tx1, ty1 = dpt(685, 38)
            cx = sx0 + (tx1 - sx0) * p_move
            cy = sy0 + (ty1 - sy0) * p_move
            cprog = (t - T_S2_CLICK_TAB) / 0.45 if t >= T_S2_CLICK_TAB else None
            draw_cursor(canvas, cx, cy, click_prog=cprog, is_touch=False)

    # ------------------------------------------------------------------
    # SCENE 3: 01B DISTRIBUSI WA & SMS + CLICK OVERLAY + CLICK PETA TAB
    # ------------------------------------------------------------------
    elif t < s3["end"]:
        lt = t - s3["start"]
        draw_top_badge(canvas, "01B  |  DISTRIBUSI WHATSAPP & AUTO-FAILOVER SMS 2G", (220, 38, 38))
        paste_rgba(canvas, DESK_SHADOW, DESK_X - DESK_PAD, DESK_Y - DESK_PAD + 10)
        paste_rgba(canvas, f01b, DESK_X, DESK_Y)

        pulse = 0.5 + 0.5 * math.sin(lt * 5.5)
        if lt < 4.2:
            # Highlight Desa Klatanlo SMS 2G Failover row
            draw_highlight_box(canvas, drect(36, 276, 945, 396), (220, 38, 38), pulse=pulse)

        # Overlay "SMS 2G Terkirim Ulang" pop-in after clicking button!
        ov_start = T_S3_CLICK_SMS + 0.10
        ov_end = T_S3_CLICK_MAP - 1.6
        if ov_start <= t <= ov_end:
            p_in = ease_back_out((t - ov_start) / 0.35)
            p_out = 1.0 - ease_in_out((t - (ov_end - 0.25)) / 0.25) if t > ov_end - 0.25 else 1.0
            sc = max(0.05, min(1.04, p_in) * p_out)
            # Translucent scrim over desktop viewport
            scrim = Image.new("RGBA", (DESK_W, DESK_H), (15, 23, 42, int(135 * min(1.0, p_in) * p_out)))
            paste_rgba(canvas, round_corners(scrim, 14), DESK_X, DESK_Y)
            ow, oh = int(ov_sms.width * sc), int(ov_sms.height * sc)
            if ow > 10 and oh > 10:
                ov_r = ov_sms.resize((ow, oh), Image.LANCZOS)
                paste_rgba(canvas, ov_r, DESK_X + (DESK_W - ow) // 2, DESK_Y + (DESK_H - oh) // 2)

        # Cursor 1: Click "Kirim Ulang Gagal SMS" (x=1305, y=152 in 1440x1000)
        if T_S3_CLICK_SMS - 1.2 <= t <= T_S3_CLICK_SMS + 0.55:
            p_m = ease_in_out((t - (T_S3_CLICK_SMS - 1.2)) / 1.05)
            sx0, sy0 = dpt(700, 340)
            tx1, ty1 = dpt(1305, 152)
            cx = sx0 + (tx1 - sx0) * p_m
            cy = sy0 + (ty1 - sy0) * p_m
            cprog = (t - T_S3_CLICK_SMS) / 0.45 if t >= T_S3_CLICK_SMS else None
            draw_cursor(canvas, cx, cy, click_prog=cprog)

        # Cursor 2: Click "Peta Zona KRB" tab (x=820, y=38 in 1440x1000)
        if t >= T_S3_CLICK_MAP - 1.25:
            p_m = ease_in_out((t - (T_S3_CLICK_MAP - 1.25)) / 1.1)
            sx0, sy0 = dpt(1150, 260)
            tx1, ty1 = dpt(820, 38)
            cx = sx0 + (tx1 - sx0) * p_m
            cy = sy0 + (ty1 - sy0) * p_m
            cprog = (t - T_S3_CLICK_MAP) / 0.45 if t >= T_S3_CLICK_MAP else None
            draw_cursor(canvas, cx, cy, click_prog=cprog)

    # ------------------------------------------------------------------
    # SCENE 4: 01C PETA ZONA KRB (4-LEVEL BPPTKG + RADAR PULSE)
    # ------------------------------------------------------------------
    elif t < s4["end"]:
        lt = t - s4["start"]
        draw_top_badge(canvas, "01C  |  PETA OPERASIONAL ZONA KRB & STATUS BTS", (70, 181, 56))
        paste_rgba(canvas, DESK_SHADOW, DESK_X - DESK_PAD, DESK_Y - DESK_PAD + 10)
        paste_rgba(canvas, f01c, DESK_X, DESK_Y)

        # Animated pulsing radar rings on Crater (494, 540), Desa Klatanlo (380, 654), Posko Boru (180, 464)
        crx, cry = dpt(494, 540)
        klx, kly = dpt(380, 654)
        pox, poy = dpt(180, 464)
        draw_radar_pulse(canvas, crx, cry, lt, (220, 38, 38), max_r=92)
        draw_radar_pulse(canvas, klx, kly, lt + 0.3, (220, 38, 38), max_r=44)
        draw_radar_pulse(canvas, pox, poy, lt + 0.6, (70, 181, 56), max_r=38)

    # ------------------------------------------------------------------
    # SCENE 5: 02 WHATSAPP -> TAP -> 03 ARTIKEL SCROLL -> OVERLAY OFFLINE
    # ------------------------------------------------------------------
    elif t < s5["end"]:
        lt = t - s5["start"]
        if t < T_S5_TAP_ART + 0.30:
            draw_top_badge(canvas, "02  |  PERINGATAN WHATSAPP 5 DETIK & CADANGAN SMS 2G", (70, 181, 56))
            draw_left_callout(
                canvas,
                "LAPIS-1 : WARGA DESA",
                "Notifikasi WhatsApp Cepat + Auto-Failover SMS 2G",
                [
                    ("Pesan Darurat 5 Detik", "Ringkasan bahaya & radius steril resmi PVMBG tanpa istilah teknis rumit."),
                    ("Cek Zona KRB via GPS", "Warga kirim lokasi GPS untuk mengetahui status KRB III & rute posko terdekat."),
                    ("Laci Cadangan SMS 2G", "Otomatis terkirim (137/160 karakter GSM-7) jika BTS internet terganggu."),
                ],
                accent=(70, 181, 56),
            )
            draw_phone_bezel(canvas, f02, MOB_X, MOB_Y)

            # Notification pulse when WA arrives
            if 0.35 <= lt < 2.2:
                p = (lt - 0.35) / 1.85
                bx1, by1 = mpt(14, 72)
                bx2, by2 = mpt(376, 360)
                draw_highlight_box(canvas, (int(bx1), int(by1), int(bx2), int(by2)), (244, 140, 86), alpha=int(210 * (1 - p)))

            # Touch pointer moves to "Baca Artikel Bahaya & Mitigasi Lengkap" (x=195, y=318 in 390x1000)
            if t >= T_S5_TAP_ART - 1.1:
                p_m = ease_in_out((t - (T_S5_TAP_ART - 1.1)) / 0.95)
                sx0, sy0 = mpt(260, 560)
                tx1, ty1 = mpt(195, 318)
                cx = sx0 + (tx1 - sx0) * p_m
                cy = sy0 + (ty1 - sy0) * p_m
                cprog = (t - T_S5_TAP_ART) / 0.35 if t >= T_S5_TAP_ART else None
                draw_cursor(canvas, cx, cy, click_prog=cprog, is_touch=True)
        else:
            draw_top_badge(canvas, "03  |  ARTIKEL BAHAYA & PANDUAN MITIGASI (SCROLLABLE)", (244, 140, 86))
            draw_left_callout(
                canvas,
                "LAPIS-2 : EDUKASI & MITIGASI",
                "Artikel Bahaya Berbasis Data Resmi PVMBG",
                [
                    ("Penjelasan Bahasa Awam", "Menerjemahkan data kegempaan & tremor menjadi tindakan yang mudah dipahami."),
                    ("Peta Skema & Checklist Evakuasi", "Dilengkapi peta sektor 6 km, lokasi posko aman, dan daftar persiapan mengungsi."),
                    ("Simpan Offline Tanpa Internet", "Panduan tetap dapat dibuka kapan saja saat jaringan seluler di desa padam."),
                ],
                accent=(244, 140, 86),
            )
            # Smooth vertical scroll from 0.0 -> 1.0 over 4.2 seconds!
            scroll_start = T_S5_TAP_ART + 0.55
            scroll_dur = 3.8
            s_frac = ease_in_out((t - scroll_start) / scroll_dur)
            phone_im = render_f03_scrolled(s_frac)
            draw_phone_bezel(canvas, phone_im, MOB_X, MOB_Y)

            # Overlay "Artikel Tersimpan Offline" pop-in after tapping "Simpan Offline"
            ov_start = T_S5_TAP_OFF + 0.10
            if t >= ov_start:
                p_in = ease_back_out((t - ov_start) / 0.35)
                sc = min(1.03, p_in)
                scrim = Image.new("RGBA", (MOB_W, MOB_H), (15, 23, 42, int(140 * min(1.0, p_in))))
                paste_rgba(canvas, round_corners(scrim, 28), MOB_X, MOB_Y)
                ow, oh = int(ov_off.width * sc), int(ov_off.height * sc)
                if ow > 10 and oh > 10:
                    ov_r = ov_off.resize((ow, oh), Image.LANCZOS)
                    paste_rgba(canvas, ov_r, MOB_X + (MOB_W - ow) // 2, MOB_Y + (MOB_H - oh) // 2)

            # Touch pointer taps "Simpan Offline" button (x=108, y=958 in 390x1000)
            if T_S5_TAP_OFF - 1.0 <= t <= T_S5_TAP_OFF + 0.45:
                p_m = ease_in_out((t - (T_S5_TAP_OFF - 1.0)) / 0.85)
                sx0, sy0 = mpt(220, 680)
                tx1, ty1 = mpt(108, 958)
                cx = sx0 + (tx1 - sx0) * p_m
                cy = sy0 + (ty1 - sy0) * p_m
                cprog = (t - T_S5_TAP_OFF) / 0.38 if t >= T_S5_TAP_OFF else None
                draw_cursor(canvas, cx, cy, click_prog=cprog, is_touch=True)

    # ------------------------------------------------------------------
    # SCENE 6: 04 REGISTRASI WARGA & CEK ZONA KRB
    # ------------------------------------------------------------------
    elif t < s6["end"]:
        lt = t - s6["start"]
        draw_top_badge(canvas, "04  |  REGISTRASI WARGA & DETEKSI ZONA KRB OTOMATIS", (59, 130, 246))
        draw_left_callout(
            canvas,
            "PENDAFTARAN CEPAT WARGA",
            "Deteksi GPS Desa & Aktifkan Cadangan SMS 2G",
            [
                ("Deteksi Lokasi Otomatis (GPS)", "Langsung memetakan rumah warga ke poligon KRB III (4.6 km dari kawah)."),
                ("Failover SMS 2G Aktif Otomatis", "Menjamin warga tetap menerima peringatan dini tanpa ketergantungan internet."),
                ("Ambang Siaga Berbasis Peran", "Notifikasi otomatis saat status naik ke Level III (Siaga) & Level IV (Awas)."),
            ],
            accent=(59, 130, 246),
        )
        draw_phone_bezel(canvas, f04, MOB_X, MOB_Y)

        pulse = 0.5 + 0.5 * math.sin(lt * 5.0)
        if 1.0 <= lt < 3.4:
            p1, p2 = mpt(26, 354), mpt(364, 424)
            draw_highlight_box(canvas, (int(p1[0]), int(p1[1]), int(p2[0]), int(p2[1])), (244, 140, 86), pulse=pulse)
        elif lt >= 3.4:
            p1, p2 = mpt(26, 514), mpt(364, 566)
            draw_highlight_box(canvas, (int(p1[0]), int(p1[1]), int(p2[0]), int(p2[1])), (70, 181, 56), pulse=pulse)

    # ------------------------------------------------------------------
    # SCENE 7: OUTRO & DESIGN SYSTEM BPPTKG 4-LEVEL SOLID VIVID
    # ------------------------------------------------------------------
    else:
        lt = t - s7["start"]
        p_in = ease_out_cubic(lt / 0.7)
        draw_top_badge(canvas, "DESIGN SYSTEM  |  STANDAR WARNA RESMI PVMBG & BPPTKG", (244, 140, 86))

        # Show crisp cropped Page 2 BPPTKG 4-Level Solid Vivid board
        px = (W - p2_w) // 2
        py = int(102 + (1 - p_in) * 26)
        paste_rgba(canvas, P2_SHADOW, px - P2_PAD, py - P2_PAD + 10)
        paste_rgba(canvas, p2_banner, px, py)

        # Closing hero lockup below
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)
        logo_sm = logo_img.resize((92, 92), Image.LANCZOS)
        ov.paste(logo_sm, ((W - 92) // 2, 622), logo_sm)
        t1 = "SIAGA MAGMA"
        t1w = d.textbbox((0, 0), t1, font=F_H1)[2]
        d.text(((W - t1w) // 2, 728), t1, font=F_H1, fill=(255, 255, 255, 255))
        t2 = "Cepat  |  Terverifikasi API PVMBG  |  Auto-Failover SMS 2G"
        t2w = d.textbbox((0, 0), t2, font=F_H2)[2]
        d.text(((W - t2w) // 2, 814), t2, font=F_H2, fill=(244, 140, 86, 255))
        paste_rgba(canvas, ov, 0, 0)

    draw_subtitle(canvas, t)
    draw_progress_bar(canvas, t)
    return canvas

# Mix master audio: Narration + UI SFX + subtle low ambient pad
def build_master_audio():
    sr = 44100
    n_samples = int(math.ceil(TOTAL_DUR * sr)) + sr
    mix = np.zeros(n_samples, dtype=np.float64)

    # Subtle warm ambient bed (very soft C-major/sus2 drone at -27dB so video feels polished)
    t_arr = np.arange(n_samples) / float(sr)
    bed = (
        0.022 * np.sin(2 * np.pi * 130.81 * t_arr)
        + 0.014 * np.sin(2 * np.pi * 196.00 * t_arr)
        + 0.010 * np.sin(2 * np.pi * 261.63 * t_arr)
        + 0.006 * np.sin(2 * np.pi * 293.66 * t_arr)
    )
    # Gentle fade in & fade out on ambient bed
    fade_in = np.minimum(1.0, t_arr / 1.5)
    fade_out = np.minimum(1.0, np.maximum(0.0, (TOTAL_DUR - t_arr) / 2.0))
    mix += bed * fade_in * fade_out

    def add_wav(path, start_sec, gain=1.0):
        with wave.open(path, "rb") as w:
            raw = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float64) / 32768.0
        idx = int(start_sec * sr)
        end = min(n_samples, idx + len(raw))
        if end > idx:
            mix[idx:end] += raw[: end - idx] * gain

    # Add all voiceover lines
    for sub in ALL_SUBS:
        add_wav(sub["wav"], sub["start"], gain=0.95)

    # Add exact UI SFX events
    for ev_t, sfx_name, gain in SFX_EVENTS:
        add_wav(os.path.join(AUDIO_DIR, sfx_name), ev_t, gain=gain)

    # Soft limiter & save 16-bit PCM WAV
    peak = np.max(np.abs(mix))
    if peak > 0.94:
        mix = mix * (0.94 / peak)
    pcm = (np.clip(mix, -1.0, 1.0) * 32767.0).astype(np.int16)
    with wave.open(OUT_MASTER_WAV, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(pcm.tobytes())

if __name__ == "__main__":
    print(f"Building master audio ({TOTAL_DUR:.2f}s)...")
    build_master_audio()

    total_frames = int(math.ceil(TOTAL_DUR * FPS))
    kf_times = [2.5, 18.85, 25.0, 34.5, 43.6, 48.0, 49.9, 55.0, 64.0]
    kf_set = {int(kt * FPS): kt for kt in kf_times}

    print(f"Rendering {total_frames} frames @ {FPS}fps (1920x1080)...")
    writer = imageio.get_writer(
        OUT_SILENT,
        fps=FPS,
        codec="libx264",
        pixelformat="yuv420p",
        quality=8,
        macro_block_size=8,
        ffmpeg_log_level="error",
    )
    for fi in range(total_frames):
        t = fi / float(FPS)
        frame_img = render_frame(t)
        if fi in kf_set:
            frame_img.save(os.path.join(KF_DIR, f"kf_{kf_set[fi]:05.2f}s.png"))
        writer.append_data(np.asarray(frame_img))
        if fi % 300 == 0:
            print(f"  Frame {fi}/{total_frames} ({t:.1f}s)")
    writer.close()

    print("Muxing H.264 video + AAC audio...")
    subprocess.run(
        [
            FFMPEG, "-y",
            "-i", OUT_SILENT,
            "-i", OUT_MASTER_WAV,
            "-c:v", "copy",
            "-c:a", "aac",
            "-b:a", "192k",
            "-shortest",
            "-movflags", "+faststart",
            OUT_FINAL,
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    sz_mb = os.path.getsize(OUT_FINAL) / (1024 * 1024)
    print(f"DONE: {OUT_FINAL} ({sz_mb:.2f} MB, {TOTAL_DUR:.2f}s)")

