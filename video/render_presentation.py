import math
import os
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
import imageio.v2 as imageio

W, H = 1920, 1080
FPS = 30
ROOT = Path(r"d:\Magma\video")
ASSETS = ROOT / "assets"
OUT_MP4 = ROOT / "siaga-magma-presentasi-1080p.mp4"
PREVIEW_DIR = ROOT / "keyframes"

# Fonts (Windows crisp system fonts)
FONT_REG = r"C:\Windows\Fonts\segoeui.ttf"
FONT_SEMI = r"C:\Windows\Fonts\seguisb.ttf"
FONT_BOLD = r"C:\Windows\Fonts\segoeuib.ttf"
FONT_MONO = r"C:\Windows\Fonts\consolab.ttf"


_SHADOW_CACHE = {}
_MASK_CACHE = {}
_FONT_CACHE = {}


def get_font(path, size):
    key = (path, size)
    if key not in _FONT_CACHE:
        try:
            _FONT_CACHE[key] = ImageFont.truetype(path, size)
        except Exception:
            _FONT_CACHE[key] = ImageFont.load_default()
    return _FONT_CACHE[key]


def ease_in_out(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


def ease_out(t):
    t = max(0.0, min(1.0, t))
    return 1.0 - (1.0 - t) ** 3


def lerp(a, b, t):
    return a + (b - a) * t


def make_backdrop():
    """Precompute a clean Civic Daylight studio backdrop (1920x1080)."""
    y = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    top = np.array([248, 250, 252], dtype=np.float32)     # #F8FAFC
    bot = np.array([226, 232, 240], dtype=np.float32)     # #E2E8F0
    grad = (top * (1 - y) + bot * y).astype(np.uint8)
    arr = np.broadcast_to(grad[:, None, :], (H, W, 3)).copy()
    return Image.fromarray(arr, mode="RGB")


def round_mask(size, radius):
    key = (size[0], size[1], radius)
    if key not in _MASK_CACHE:
        mask = Image.new("L", size, 0)
        d = ImageDraw.Draw(mask)
        d.rounded_rectangle([0, 0, size[0], size[1]], radius=radius, fill=255)
        _MASK_CACHE[key] = mask
    return _MASK_CACHE[key]


def paste_rounded_shadow(canvas, img, box, radius=18, shadow_alpha=42, border_color=(203, 213, 225)):
    """Paste img into box (x, y, w, h) with crisp rounded corners, subtle border, and cached soft shadow."""
    x, y, w, h = [int(round(v)) for v in box]
    pad = 24
    skey = (w, h, radius, shadow_alpha)
    if skey not in _SHADOW_CACHE:
        sh = Image.new("RGBA", (w + pad * 2, h + pad * 2), (0, 0, 0, 0))
        sd = ImageDraw.Draw(sh)
        sd.rounded_rectangle([pad, pad + 8, pad + w, pad + h + 8], radius=radius, fill=(15, 23, 42, shadow_alpha))
        _SHADOW_CACHE[skey] = sh.filter(ImageFilter.GaussianBlur(14))
    sh = _SHADOW_CACHE[skey]
    canvas.paste(sh, (x - pad, y - pad), sh)

    resized = img if img.size == (w, h) else img.resize((w, h), Image.Resampling.BILINEAR)
    mask = round_mask((w, h), radius)
    canvas.paste(resized, (x, y), mask)

    if border_color:
        bd = ImageDraw.Draw(canvas)
        bd.rounded_rectangle([x, y, x + w, y + h], radius=radius, outline=border_color, width=2)


def crop_zoom_pan(img, zoom, cx_norm, cy_norm, out_w, out_h):
    """Crop from high-res source img centered around (cx_norm, cy_norm) at zoom factor, scaled to (out_w, out_h)."""
    iw, ih = img.size
    target_ar = out_w / out_h
    src_ar = iw / ih

    if src_ar > target_ar:
        base_h = ih
        base_w = ih * target_ar
    else:
        base_w = iw
        base_h = iw / target_ar

    crop_w = base_w / zoom
    crop_h = base_h / zoom

    cx = cx_norm * iw
    cy = cy_norm * ih

    left = max(0.0, min(iw - crop_w, cx - crop_w / 2.0))
    top = max(0.0, min(ih - crop_h, cy - crop_h / 2.0))
    right = left + crop_w
    bottom = top + crop_h

    cropped = img.crop((left, top, right, bottom))
    return cropped.resize((out_w, out_h), Image.Resampling.BILINEAR)


def draw_caption_bar(canvas, chapter, headline, progress_norm):
    """Draw a clean Civic Daylight bottom presentation bar with chapter pill, caption, and progress bar."""
    bar_h = 112
    bar_y = H - bar_h
    d = ImageDraw.Draw(canvas)
    d.rectangle([0, bar_y, W, H], fill=(255, 255, 255))
    d.line([0, bar_y, W, bar_y], fill=(203, 213, 225), width=2)

    # Progress bar along top of caption bar
    prog_w = int(W * max(0.0, min(1.0, progress_norm)))
    if prog_w > 0:
        d.rectangle([0, bar_y, prog_w, bar_y + 4], fill=(194, 65, 12))  # #C2410C PVMBG Siaga

    # Chapter pill
    f_pill = get_font(FONT_BOLD, 18)
    f_cap = get_font(FONT_SEMI, 26)
    f_brand = get_font(FONT_BOLD, 18)

    pw = int(d.textlength(chapter, font=f_pill)) + 28
    px, py = 48, bar_y + 34
    d.rounded_rectangle([px, py, px + pw, py + 42], radius=8, fill=(255, 237, 213), outline=(251, 146, 60), width=2)
    d.text((px + 14, py + 9), chapter, font=f_pill, fill=(154, 52, 18))

    # Main caption text
    d.text((px + pw + 24, bar_y + 37), headline, font=f_cap, fill=(15, 23, 42))

    # Right tag
    tag = "SIAGA MAGMA  |  HACKATHON ESDM"
    tw = int(d.textlength(tag, font=f_brand))
    d.text((W - tw - 48, bar_y + 43), tag, font=f_brand, fill=(100, 116, 139))


def render_intro(backdrop, logo, local_t, dur, global_prog):
    frame = backdrop.copy()
    d = ImageDraw.Draw(frame)

    # Top accent bar
    d.rectangle([0, 0, W, 8], fill=(194, 65, 12))

    # Logo entrance
    p_logo = ease_out(local_t / 1.0)
    logo_sz = int(lerp(130, 188, p_logo))
    logo_r = logo.resize((logo_sz, logo_sz), Image.Resampling.LANCZOS)
    lx = (W - logo_sz) // 2
    ly = int(lerp(220, 170, p_logo))
    frame.paste(logo_r, (lx, ly), logo_r)

    # Title & subtitle
    p_txt = ease_out((local_t - 0.5) / 1.0)
    if p_txt > 0.01:
        f_title = get_font(FONT_BOLD, 74)
        f_sub = get_font(FONT_SEMI, 32)
        f_desc = get_font(FONT_REG, 24)

        title = "SIAGA MAGMA"
        tw = int(d.textlength(title, font=f_title))
        d.text(((W - tw) // 2, int(lerp(420, 386, p_txt))), title, font=f_title, fill=(15, 23, 42))

        sub = "Akselerator Peringatan Dini Gunung Api Berbasis Agentic AI"
        sw = int(d.textlength(sub, font=f_sub))
        d.text(((W - sw) // 2, int(lerp(510, 482, p_txt))), sub, font=f_sub, fill=(194, 65, 12))

        desc = "Konversi otomatis data resmi API MAGMA (PVMBG) menjadi artikel mitigasi bahasa awam via WhatsApp & SMS 2G"
        dw = int(d.textlength(desc, font=f_desc))
        d.text(((W - dw) // 2, int(lerp(568, 540, p_txt))), desc, font=f_desc, fill=(71, 85, 105))

    # 3 architecture flow pills
    pills = [
        ("01", "API Resmi MAGMA PVMBG", "Data VAR, VONA & Peta KRB", (220, 252, 231), (22, 101, 52), (134, 239, 172)),
        ("02", "Agentic AI + Fact-Checker", "Guardrail 4/4 Anti-Halusinasi", (239, 246, 255), (29, 78, 216), (147, 197, 253)),
        ("03", "WhatsApp & Failover SMS 2G", "Tetap Sampai Saat Internet Mati", (255, 247, 237), (154, 52, 18), (251, 146, 60)),
    ]
    f_num = get_font(FONT_MONO, 20)
    f_pt = get_font(FONT_BOLD, 24)
    f_ps = get_font(FONT_REG, 19)

    card_w, card_h, gap = 460, 128, 36
    start_x = (W - (card_w * 3 + gap * 2)) // 2
    base_y = 650

    for idx, (num, pt, ps, bg, fg, bd_col) in enumerate(pills):
        delay = 1.4 + idx * 0.45
        p = ease_out((local_t - delay) / 0.7)
        if p <= 0.01:
            continue
        cx = start_x + idx * (card_w + gap)
        cy = int(lerp(base_y + 40, base_y, p))
        d.rounded_rectangle([cx, cy, cx + card_w, cy + card_h], radius=16, fill=(255, 255, 255), outline=(203, 213, 225), width=2)
        d.rounded_rectangle([cx + 20, cy + 20, cx + 68, cy + 56], radius=8, fill=bg, outline=bd_col, width=2)
        d.text((cx + 31, cy + 27), num, font=f_num, fill=fg)
        d.text((cx + 84, cy + 22), pt, font=f_pt, fill=(15, 23, 42))
        d.text((cx + 84, cy + 62), ps, font=f_ps, fill=(71, 85, 105))

    draw_caption_bar(frame, "PEMBUKA", "Menjembatani data teknis PVMBG menjadi aksi penyelamatan cepat bagi warga lereng gunung", global_prog)
    return frame


def render_desktop_scene(backdrop, img, local_t, dur, global_prog, chapter, caption_full, caption_zoom, zoom_target, zoom_max=1.48):
    frame = backdrop.copy()
    stage_w, stage_h = 1600, 900
    stage_x = (W - stage_w) // 2
    stage_y = 36

    # Hold full overview for 0..3.0s, zoom in 3.0..5.2s, hold zoomed 5.2..end
    if local_t < 2.8:
        z = 1.0
        cx, cy = 0.5, 0.5
        cap = caption_full
    elif local_t < 5.0:
        p = ease_in_out((local_t - 2.8) / 2.2)
        z = lerp(1.0, zoom_max, p)
        cx = lerp(0.5, zoom_target[0], p)
        cy = lerp(0.5, zoom_target[1], p)
        cap = caption_full if p < 0.5 else caption_zoom
    else:
        # Subtle drift while zoomed so it stays alive
        drift = (local_t - 5.0) / max(1.0, dur - 5.0)
        z = zoom_max + 0.04 * drift
        cx, cy = zoom_target[0], zoom_target[1]
        cap = caption_zoom

    view = crop_zoom_pan(img, z, cx, cy, stage_w, stage_h)
    paste_rounded_shadow(frame, view, (stage_x, stage_y, stage_w, stage_h), radius=16)
    draw_caption_bar(frame, chapter, cap, global_prog)
    return frame


def render_mobile_trio(backdrop, m1, m2, m3, ov_off, local_t, dur, global_prog):
    frame = backdrop.copy()
    d = ImageDraw.Draw(frame)

    # Clean section title above phones
    f_head = get_font(FONT_BOLD, 28)
    f_lbl = get_font(FONT_BOLD, 19)
    head_txt = "Pengalaman Warga Tanpa Instal Aplikasi Baru: WhatsApp -> Artikel Mitigasi -> Cek Zona KRB"
    hw = int(d.textlength(head_txt, font=f_head))
    d.text(((W - hw) // 2, 18), head_txt, font=f_head, fill=(15, 23, 42))

    # Determine active focus phone (0: 0..4s, 1: 4..8.5s with overlay at 6..8s, 2: 8.5..12.5s)
    if local_t < 4.0:
        focus_idx = 0
        cap = "Pesan siaga 5-detik-baca di WhatsApp, fitur Share Location cek KRB III, dan SMS 2G otomatis"
    elif local_t < 8.5:
        focus_idx = 1
        cap = "Artikel mitigasi bahasa awam lengkap dengan peta sektoral, jalur lahar, dan simpan offline"
    else:
        focus_idx = 2
        cap = "Registrasi nomor warga berbasis GPS desa dengan kategori penerima & ambang notifikasi SIAGA+"

    phones = [
        (m1, "1. WhatsApp Siaga & SMS 2G"),
        (m2, "2. Artikel Mitigasi (Scrollable)"),
        (m3, "3. Registrasi & Cek Zona KRB"),
    ]
    base_w, base_h = 300, 770
    gap = 128
    total_w = base_w * 3 + gap * 2
    start_x = (W - total_w) // 2
    base_y = 132

    for i, (pimg, plabel) in enumerate(phones):
        is_focus = (i == focus_idx)
        scale = 1.03 if is_focus else 0.96
        pw = int(base_w * scale)
        ph = int(base_h * scale)
        px = start_x + i * (base_w + gap) + (base_w - pw) // 2
        py = base_y + (base_h - ph) // 2

        # Outer smartphone bezel
        bez = 10
        d.rounded_rectangle(
            [px - bez, py - bez, px + pw + bez, py + ph + bez],
            radius=28,
            fill=(15, 23, 42),
            outline=(194, 65, 12) if is_focus else (148, 163, 184),
            width=4 if is_focus else 2,
        )
        paste_rounded_shadow(frame, pimg, (px, py, pw, ph), radius=20, shadow_alpha=52 if is_focus else 24, border_color=None)

        # Pop-in Overlay "Artikel Tersimpan Offline" on Phone 2 between 5.8s and 8.3s
        if i == 1 and 5.8 <= local_t <= 8.3:
            op = ease_out(min(1.0, (local_t - 5.8) / 0.4))
            # True translucent dim scrim over Phone 2
            scrim_color = Image.new("RGB", (pw, ph), (15, 23, 42))
            scrim_alpha = int(115 * op)
            scrim_mask = round_mask((pw, ph), 20).point(lambda v, a=scrim_alpha: (v * a) // 255)
            frame.paste(scrim_color, (px, py), scrim_mask)
            ow = int(pw * 0.88 * lerp(0.92, 1.0, op))
            oh = int(ow * (ov_off.height / ov_off.width))
            ox = px + (pw - ow) // 2
            oy = py + (ph - oh) // 2
            paste_rounded_shadow(frame, ov_off, (ox, oy, ow, oh), radius=14, shadow_alpha=60)

        # Label above phone
        lw = int(d.textlength(plabel, font=f_lbl))
        d.text((px + (pw - lw) // 2, py - 44), plabel, font=f_lbl, fill=(194, 65, 12) if is_focus else (71, 85, 105))

    draw_caption_bar(frame, "PENGALAMAN WARGA", cap, global_prog)
    return frame


def render_outro(backdrop, logo, local_t, dur, global_prog):
    frame = backdrop.copy()
    d = ImageDraw.Draw(frame)
    d.rectangle([0, 0, W, 8], fill=(194, 65, 12))

    p = ease_out(local_t / 0.9)
    logo_sz = 176
    logo_r = logo.resize((logo_sz, logo_sz), Image.Resampling.LANCZOS)
    frame.paste(logo_r, ((W - logo_sz) // 2, int(lerp(185, 155, p))), logo_r)

    f_title = get_font(FONT_BOLD, 68)
    f_sub = get_font(FONT_SEMI, 32)
    f_card_t = get_font(FONT_BOLD, 23)
    f_card_s = get_font(FONT_REG, 17)
    f_foot = get_font(FONT_SEMI, 22)

    t1 = "SIAGA MAGMA"
    d.text(((W - int(d.textlength(t1, font=f_title))) // 2, 360), t1, font=f_title, fill=(15, 23, 42))
    t2 = "Cepat, Terverifikasi PVMBG, Tetap Sampai Tanpa Internet"
    d.text(((W - int(d.textlength(t2, font=f_sub))) // 2, 452), t2, font=f_sub, fill=(194, 65, 12))

    cards = [
        ("100% Terverifikasi PVMBG", "Fact-Checker 4/4 + Fallback Deterministik", (220, 252, 231), (22, 101, 52)),
        ("Artikel Bahasa Awam", "Konversi data teknis VAR ke aksi evakuasi", (239, 246, 255), (29, 78, 216)),
        ("Auto-Failover SMS 2G", "Otomatis ke GSM-7 saat sinyal data putus", (255, 247, 237), (154, 52, 18)),
    ]
    cw, ch, gap = 480, 128, 28
    sx = (W - (cw * 3 + gap * 2)) // 2
    cy = 556
    for i, (ct, cs, bg, fg) in enumerate(cards):
        cx = sx + i * (cw + gap)
        d.rounded_rectangle([cx, cy, cx + cw, cy + ch], radius=16, fill=(255, 255, 255), outline=(203, 213, 225), width=2)
        d.rounded_rectangle([cx + 20, cy + 20, cx + cw - 20, cy + 60], radius=8, fill=bg)
        d.text((cx + 34, cy + 26), ct, font=f_card_t, fill=fg)
        d.text((cx + 24, cy + 76), cs, font=f_card_s, fill=(51, 65, 85))

    foot = "Prototipe Hackathon Kementerian ESDM  |  Badan Geologi  |  PVMBG"
    d.text(((W - int(d.textlength(foot, font=f_foot))) // 2, 760), foot, font=f_foot, fill=(71, 85, 105))

    draw_caption_bar(frame, "PENUTUP", "Siap mendukung pengurangan risiko bencana geologi bersama MAGMA Indonesia", 1.0)
    return frame


def blend(im1, im2, alpha):
    return Image.blend(im1, im2, max(0.0, min(1.0, alpha)))


def main():
    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)
    backdrop = make_backdrop()

    logo = Image.open(ASSETS / "logo_magma.png").convert("RGBA")
    f01 = Image.open(ASSETS / "01_command_center.png").convert("RGB")
    f01b = Image.open(ASSETS / "01b_distribusi.png").convert("RGB")
    f01c = Image.open(ASSETS / "01c_peta_krb.png").convert("RGB")
    m02 = Image.open(ASSETS / "02_whatsapp.png").convert("RGB")
    m03 = Image.open(ASSETS / "03_artikel.png").convert("RGB")
    m04 = Image.open(ASSETS / "04_registrasi.png").convert("RGB")
    ov_off = Image.open(ASSETS / "overlay_offline.png").convert("RGB")

    # Scene schedule: (name, duration_sec, renderer_fn)
    scenes = [
        ("intro", 6.5, lambda lt, d, gp: render_intro(backdrop, logo, lt, d, gp)),
        (
            "command_center",
            11.0,
            lambda lt, d, gp: render_desktop_scene(
                backdrop,
                f01,
                lt,
                d,
                gp,
                "01 COMMAND CENTER",
                "Dashboard terpadu: API MAGMA (VAR) -> Pipeline 3 Agen -> Kontrol Siaran BPBD",
                "Fact-Checker Guardrail memastikan angka radius & status 100% cocok dengan PVMBG",
                zoom_target=(0.48, 0.56),
                zoom_max=1.52,
            ),
        ),
        (
            "distribusi",
            9.0,
            lambda lt, d, gp: render_desktop_scene(
                backdrop,
                f01b,
                lt,
                d,
                gp,
                "02 DISTRIBUSI & SMS",
                "Pemantauan log pengiriman 6 desa KRB dengan inspektor timeline failover real-time",
                "BTS data gangguan > 120 dtk di Desa Klatanlo otomatis dialihkan ke SMS 2G GSM-7",
                zoom_target=(0.56, 0.42),
                zoom_max=1.45,
            ),
        ),
        (
            "peta_krb",
            9.0,
            lambda lt, d, gp: render_desktop_scene(
                backdrop,
                f01c,
                lt,
                d,
                gp,
                "03 PETA ZONA KRB",
                "Peta operasional KRB I-III, irisan sektoral 6 km BD-TL, sungai lahar & rute posko",
                "Visualisasi titik desa KRB III terdampak gangguan BTS dan jalur evakuasi ke Posko Boru",
                zoom_target=(0.38, 0.52),
                zoom_max=1.46,
            ),
        ),
        ("mobile_trio", 12.5, lambda lt, d, gp: render_mobile_trio(backdrop, m02, m03, m04, ov_off, lt, d, gp)),
        ("outro", 6.0, lambda lt, d, gp: render_outro(backdrop, logo, lt, d, gp)),
    ]

    total_sec = sum(s[1] for s in scenes)
    total_frames = int(round(total_sec * FPS))
    xfade_sec = 0.55

    # Precompute scene start/end times
    timeline = []
    cur = 0.0
    for name, dur, fn in scenes:
        timeline.append((name, cur, cur + dur, dur, fn))
        cur += dur

    keyframe_times = {3.5: "kf_01_intro.png", 14.0: "kf_02_command_zoom.png", 23.0: "kf_03_distribusi_zoom.png", 32.0: "kf_04_peta_krb.png", 42.5: "kf_05_mobile_trio.png", 51.5: "kf_06_outro.png"}
    saved_kf = set()

    print(f"Rendering {total_frames} frames ({total_sec:.1f}s @ {FPS}fps) to {OUT_MP4}...")
    writer = imageio.get_writer(
        str(OUT_MP4),
        fps=FPS,
        codec="libx264",
        pixelformat="yuv420p",
        quality=8,
        macro_block_size=8,
    )

    try:
        for fi in range(total_frames):
            t = fi / FPS
            gp = t / total_sec

            # Find active scene
            idx = 0
            for i, (_, st, en, _, _) in enumerate(timeline):
                if st <= t < en:
                    idx = i
                    break
            else:
                idx = len(timeline) - 1

            _, st, en, dur, fn = timeline[idx]
            img = fn(t - st, dur, gp)

            # Smooth crossfade into next scene
            if idx + 1 < len(timeline) and (en - t) < xfade_sec:
                _, nst, _, ndur, nfn = timeline[idx + 1]
                alpha = ease_in_out(1.0 - (en - t) / xfade_sec)
                nxt = nfn(0.0, ndur, gp)
                img = blend(img, nxt, alpha)

            # Save verification keyframes
            for kt, kname in keyframe_times.items():
                if kname not in saved_kf and t >= kt:
                    img.save(PREVIEW_DIR / kname)
                    saved_kf.add(kname)

            writer.append_data(np.asarray(img))
            if fi % 180 == 0:
                print(f"  Progress: {fi}/{total_frames} frames ({100.0 * fi / total_frames:.0f}%)", flush=True)
    finally:
        writer.close()

    size_mb = OUT_MP4.stat().st_size / (1024 * 1024)
    print(f"DONE: {OUT_MP4} ({size_mb:.2f} MB, {total_sec:.1f}s)")


if __name__ == "__main__":
    main()

