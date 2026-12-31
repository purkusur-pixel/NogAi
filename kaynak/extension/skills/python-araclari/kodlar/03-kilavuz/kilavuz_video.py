"""Adımları seslendirip yakınlaşmalı, müzikli kılavuz videosu çeker

Kullanım: python kodlar/03-kilavuz/kilavuz_video.py [dosya] [muzik]
  dosya: varsayılan ornek/adimlar.json
  muzik: varsayılan ornek/muzik.wav
Kurulum: pip install pillow matplotlib edge-tts
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

def ff(*a):
    """ffmpeg'i sessizce çalıştırır"""
    import subprocess
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *map(str, a)], check=True)


def sure_bul(dosya):
    """Ses/video süresi (saniye)"""
    import subprocess
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", dosya]))


def yazitipi(boy, kalin=False):
    """Türkçe harfleri destekleyen yazı tipi"""
    from matplotlib import font_manager
    from PIL import ImageFont
    return ImageFont.truetype(font_manager.findfont(font_manager.FontProperties(family="DejaVu Sans", weight="bold" if kalin else "normal")), boy)


def seslendir(metin, dosya, erkek=False):
    """Metni sese çevirir: önce edge-tts (internet), olmazsa espeak-ng"""
    import subprocess
    try:
        import asyncio, edge_tts
        asyncio.run(edge_tts.Communicate(metin, "tr-TR-AhmetNeural" if erkek else "tr-TR-EmelNeural").save(dosya + ".mp3"))
        gecici = dosya + ".mp3"
    except Exception:
        gecici = dosya + ".tmp.wav"
        subprocess.run(["espeak-ng", "-v", "tr+m3" if erkek else "tr+f2", "-s", "150", "-w", gecici, metin], check=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", gecici, "-ar", "44100", "-ac", "2", dosya], check=True)
    os.remove(gecici)


import json
from PIL import Image, ImageDraw
dosya = A(1, "ornek/adimlar.json"); muzik = A(2, "ornek/muzik.wav"); v = json.load(open(dosya, encoding="utf-8")); parca = []
for i, a in enumerate(v["adimlar"], 1):
    k = f"cikti/kv{i}"; seslendir(f"{i}. adım. {a['aciklama']}", k + ".wav"); im = Image.open(a["resim"]).convert("RGB"); o = min(1280 / im.width, 620 / im.height)
    z = Image.new("RGB", (1280, 720), "#111827"); im = im.resize((int(im.width * o), int(im.height * o))); x0 = (1280 - im.width) // 2; z.paste(im, (x0, 0)); d = ImageDraw.Draw(z); x, y = x0 + a["x"] * o, a["y"] * o
    d.ellipse((x - 38, y - 38, x + 38, y + 38), outline="#ff3b3b", width=6); d.text((640, 670), f"{i}. {a['aciklama']}", font=yazitipi(28), fill="white", anchor="mm"); z.save(k + ".png")
    ff("-loop", "1", "-i", k + ".png", "-i", k + ".wav", "-af", "apad=pad_dur=0.6", "-t", sure_bul(k + ".wav") + 0.6, "-r", "25", "-pix_fmt", "yuv420p", k + ".mp4"); parca.append(k + ".mp4")
open("cikti/kv.txt", "w").write("".join(f"file '{os.path.basename(p)}'\n" for p in parca))
ff("-f", "concat", "-safe", "0", "-i", "cikti/kv.txt", "-stream_loop", "-1", "-i", muzik, "-filter_complex", "[1:a]volume=0.08[m];[0:a][m]amix=inputs=2:duration=first:normalize=0[a]", "-map", "0:v", "-map", "[a]", "-c:v", "copy", "cikti/kilavuz.mp4")
