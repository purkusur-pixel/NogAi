"""Podcast sesine dalga animasyonu ve başlık ekleyip video yapar

Kullanım: python kodlar/04-ses/podcast_video.py [ses] [baslik] [srt]
  ses: varsayılan ornek/konusma.wav
  baslik: varsayılan Yapay Zekâ Sohbetleri
  srt: varsayılan (boş)
Kurulum: pip install pillow matplotlib
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

def ff(*a):
    """ffmpeg'i sessizce çalıştırır"""
    import subprocess
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *map(str, a)], check=True)


def yazitipi(boy, kalin=False):
    """Türkçe harfleri destekleyen yazı tipi"""
    from matplotlib import font_manager
    from PIL import ImageFont
    return ImageFont.truetype(font_manager.findfont(font_manager.FontProperties(family="DejaVu Sans", weight="bold" if kalin else "normal")), boy)


from PIL import Image, ImageDraw
ses = A(1, "ornek/konusma.wav"); baslik = A(2, "Yapay Zekâ Sohbetleri"); srt = A(3, "")
z = Image.new("RGB", (1280, 720), "#14213d"); d = ImageDraw.Draw(z); d.text((640, 150), baslik, font=yazitipi(54, True), fill="white", anchor="mm")
for x, r, t in ((440, "#fca311", "Ayşe"), (840, "#4f9dff", "Mehmet")): d.ellipse((x - 70, 240, x + 70, 380), fill=r); d.text((x, 310), t[0], font=yazitipi(64, True), fill="white", anchor="mm"); d.text((x, 410), t, font=yazitipi(24), fill="white", anchor="mm")
z.save("cikti/pod.png"); alt = f",subtitles={srt}" if srt else ""
ff("-loop", "1", "-i", "cikti/pod.png", "-i", ses, "-filter_complex", f"[1:a]showwaves=s=1000x140:mode=cline:colors=white:rate=25[w];[0:v][w]overlay=140:460:format=auto{alt},format=yuv420p[v]", "-map", "[v]", "-map", "1:a", "-shortest", "cikti/podcast.mp4")
