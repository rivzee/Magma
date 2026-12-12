import asyncio
import json
import os
import shutil
import subprocess
import wave
import numpy as np
import edge_tts
import imageio_ffmpeg

BASE = r"d:\Magma\video"
FRAMES_DIR = os.path.join(BASE, "frames_v2")
AUDIO_DIR = os.path.join(BASE, "audio_v2")
os.makedirs(FRAMES_DIR, exist_ok=True)
os.makedirs(AUDIO_DIR, exist_ok=True)

# 1. Copy freshly exported high-res FigCraft screenshots
SRC_BASE = r"C:\Users\Administrator\.gemini\antigravity\brain\14c3c595-f6bb-4789-a228-4c69b998d224\.system_generated\steps"
COPIES = {
    "01_command_center.png": f"{SRC_BASE}\\783\\media_0.png",
    "01b_distribusi.png": f"{SRC_BASE}\\784\\media_0.png",
    "01c_peta_krb.png": f"{SRC_BASE}\\785\\media_0.png",
    "02_whatsapp.png": f"{SRC_BASE}\\786\\media_0.png",
    "03_artikel.png": f"{SRC_BASE}\\787\\media_0.png",
    "04_registrasi.png": f"{SRC_BASE}\\789\\media_0.png",
    "ov_offline.png": f"{SRC_BASE}\\790\\media_0.png",
    "ov_sms.png": f"{SRC_BASE}\\791\\media_0.png",
    "p2_design_system.png": f"{SRC_BASE}\\792\\media_0.png",
    "card5_checklist.png": f"{SRC_BASE}\\793\\media_0.png",
    "card6_riwayat.png": f"{SRC_BASE}\\794\\media_0.png",
}
for dst_name, src_path in COPIES.items():
    shutil.copy2(src_path, os.path.join(FRAMES_DIR, dst_name))

# 2. Narration segments (Indonesian Male Neural Voice: id-ID-ArdiNeural)
VOICE = "id-ID-ArdiNeural"
RATE = "+12%"

SCENES = [
    {
        "id": "s1_intro",
        "lines": [
            "SIAGA MAGMA. Notifikasi siaga gunung api berbasis Agentic AI dari API resmi MAGMA Indonesia."
        ],
        "pad_before": 0.25,
        "pad_after": 0.35,
    },
    {
        "id": "s2_command",
        "lines": [
            "Saat Gunung Lewotobi naik ke Level Tiga Siaga, tiga agen AI mengubah data PVMBG menjadi panduan bahasa awam.",
            "Agen Fact-Checker memverifikasi empat parameter utama tanpa memprediksi jam letusan."
        ],
        "pad_before": 0.2,
        "pad_after": 0.6,
    },
    {
        "id": "s3_distribusi",
        "lines": [
            "Saat sinyal data BTS Desa Klatanlo terganggu, sistem otomatis beralih ke SMS dua G.",
            "Operator BPBD dapat memicu kirim ulang SMS cadangan cukup dengan satu klik."
        ],
        "pad_before": 0.2,
        "pad_after": 0.6,
    },
    {
        "id": "s4_peta",
        "lines": [
            "Peta geospasial KRB menampilkan empat zona warna resmi BPPTKG, sektor bahaya enam kilometer, dan rute evakuasi ke Posko Boru."
        ],
        "pad_before": 0.2,
        "pad_after": 0.45,
    },
    {
        "id": "s5_mobile_flow",
        "lines": [
            "Warga menerima peringatan WhatsApp dalam lima detik lengkap dengan cadangan SMS dua G.",
            "Satu ketukan membuka artikel mitigasi yang dapat digulir, lengkap dengan peta, checklist evakuasi, dan simpan offline."
        ],
        "pad_before": 0.25,
        "pad_after": 0.5,
    },
    {
        "id": "s6_registrasi",
        "lines": [
            "Warga cukup mendeteksi GPS desa untuk mengecek zona KRB tiga dan mengaktifkan cadangan SMS otomatis."
        ],
        "pad_before": 0.2,
        "pad_after": 0.35,
    },
    {
        "id": "s7_outro",
        "lines": [
            "Terstandar empat tingkat warna resmi PVMBG dan BPPTKG. SIAGA MAGMA: cepat, terverifikasi, dan menyelamatkan."
        ],
        "pad_before": 0.25,
        "pad_after": 0.85,
    },
]

FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()

def mp3_to_wav_and_dur(mp3_path, wav_path):
    subprocess.run(
        [FFMPEG, "-y", "-i", mp3_path, "-ar", "44100", "-ac", "1", wav_path],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    with wave.open(wav_path, "rb") as w:
        return w.getnframes() / float(w.getframerate())

async def gen_all_tts():
    timeline = []
    cur_t = 0.0
    for sc in SCENES:
        sc_start = cur_t
        t = cur_t + sc["pad_before"]
        sub_entries = []
        for idx, line in enumerate(sc["lines"]):
            mp3_p = os.path.join(AUDIO_DIR, f"{sc['id']}_{idx}.mp3")
            wav_p = os.path.join(AUDIO_DIR, f"{sc['id']}_{idx}.wav")
            comm = edge_tts.Communicate(line, VOICE, rate=RATE)
            await comm.save(mp3_p)
            dur = mp3_to_wav_and_dur(mp3_p, wav_p)
            sub_entries.append({
                "text": line,
                "wav": wav_p,
                "start": round(t, 3),
                "end": round(t + dur, 3),
                "dur": round(dur, 3),
            })
            t += dur + 0.22
        sc_end = t - 0.22 + sc["pad_after"]
        timeline.append({
            "id": sc["id"],
            "start": round(sc_start, 3),
            "end": round(sc_end, 3),
            "dur": round(sc_end - sc_start, 3),
            "subs": sub_entries,
        })
        cur_t = sc_end
    return timeline, round(cur_t, 3)

# 3. Synthesize crisp UI SFX (click, chime, ping)
def save_wav(path, samples, sr=44100):
    samples = np.clip(samples, -1.0, 1.0)
    pcm = (samples * 32767.0).astype(np.int16)
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(pcm.tobytes())

def build_sfx():
    sr = 44100
    # Crisp UI mouse/tap click (35ms woody tactile tick)
    t = np.linspace(0, 0.045, int(sr * 0.045), endpoint=False)
    click = (
        0.55 * np.sin(2 * np.pi * 1650 * t) * np.exp(-t * 140)
        + 0.35 * np.sin(2 * np.pi * 820 * t) * np.exp(-t * 95)
    )
    save_wav(os.path.join(AUDIO_DIR, "sfx_click.wav"), click, sr)

    # Pleasant overlay confirmation chime (two-tone C6 -> E6)
    t2 = np.linspace(0, 0.38, int(sr * 0.38), endpoint=False)
    chime = (
        0.35 * np.sin(2 * np.pi * 1046.5 * t2) * np.exp(-t2 * 11)
        + 0.35 * np.sin(2 * np.pi * 1318.5 * np.maximum(0, t2 - 0.08)) * (t2 >= 0.08) * np.exp(-np.maximum(0, t2 - 0.08) * 10)
    )
    save_wav(os.path.join(AUDIO_DIR, "sfx_chime.wav"), chime, sr)

    # Subtle WhatsApp / Alert notification ping (G5 -> D6)
    t3 = np.linspace(0, 0.30, int(sr * 0.30), endpoint=False)
    ping = (
        0.38 * np.sin(2 * np.pi * 784.0 * t3) * np.exp(-t3 * 16)
        + 0.38 * np.sin(2 * np.pi * 1174.7 * np.maximum(0, t3 - 0.07)) * (t3 >= 0.07) * np.exp(-np.maximum(0, t3 - 0.07) * 13)
    )
    save_wav(os.path.join(AUDIO_DIR, "sfx_ping.wav"), ping, sr)

if __name__ == "__main__":
    build_sfx()
    timeline, total_dur = asyncio.run(gen_all_tts())
    out = {"total_dur": total_dur, "scenes": timeline}
    with open(os.path.join(AUDIO_DIR, "timeline.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2, ensure_ascii=False)
    print(f"TOTAL DURATION: {total_dur:.2f}s")
    for s in timeline:
        print(f"  {s['id']}: {s['start']:.2f}s -> {s['end']:.2f}s ({s['dur']:.2f}s)")

