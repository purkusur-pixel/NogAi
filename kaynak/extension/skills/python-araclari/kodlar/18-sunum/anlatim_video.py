"""Notlardan seslendirmeli, müzikli ders videosu yapar (NotebookLM benzeri)

Kullanım: python kodlar/18-sunum/anlatim_video.py [dosya] [muzik]
  dosya: varsayılan ornek/notlar.md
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


import re, textwrap
from PIL import Image, ImageDraw
dosya = A(1, "ornek/notlar.md"); muzik = A(2, "ornek/muzik.wav"); m = open(dosya, encoding="utf-8").read(); ana = re.search(r"^# (.+)", m, re.M)[1]; B = [(ana, [], f"Merhaba. Bugünkü konumuz: {ana}.")] + [(b.splitlines()[0], (l := re.findall(r"^- (.+)", b, re.M)), b.splitlines()[0] + " " + ". ".join(l) + ".") for b in m.split("\n## ")[1:]]; V = []
for i, (b, l, soz) in enumerate(B):
    k = f"cikti/av{i}"; seslendir(soz, k + ".wav"); s = sure_bul(k + ".wav") + .8; n = max(len(l), 1); K = []
    for j in range(n):  # maddeler sırayla belirir
        z = Image.new("RGB", (1280, 720), "#12203a"); d = ImageDraw.Draw(z); y = 90 if l else 290; d.rectangle((0, 0, 14, 720), fill="#ffb703")
        for t in textwrap.wrap(b, 30): d.text((90, y), t, font=yazitipi(52, True), fill="#ffb703"); y += 66
        y += 40
        for t in l[:j + 1]:
            for x, u in enumerate(textwrap.wrap(t, 48)): d.text((100, y), ("• " if x == 0 else "  ") + u, font=yazitipi(34), fill="white"); y += 48
            y += 22
        d.rectangle((0, 708, int(1280 * (i + (j + 1) / n) / len(B)), 720), fill="#ffb703"); z.save(f"{k}_{j}.png"); K.append(f"file 'av{i}_{j}.png'\nduration {s / n:.3f}\n")
    open(k + ".txt", "w").write("".join(K) + f"file 'av{i}_{n - 1}.png'\n"); ff("-f", "concat", "-safe", "0", "-i", k + ".txt", "-i", k + ".wav", "-af", "apad", "-t", f"{s:.3f}", "-vf", "fps=25,format=yuv420p", "-ar", "44100", k + ".mp4"); V.append(f"file 'av{i}.mp4'\n")
open("cikti/av.txt", "w").write("".join(V)); ff("-f", "concat", "-safe", "0", "-i", "cikti/av.txt", "-stream_loop", "-1", "-i", muzik, "-filter_complex", "[1:a]volume=0.05[m];[0:a][m]amix=inputs=2:duration=first:normalize=0[a]", "-map", "0:v", "-map", "[a]", "-c:v", "copy", "cikti/anlatim.mp4"); print(round(sure_bul("cikti/anlatim.mp4")), "saniye")
