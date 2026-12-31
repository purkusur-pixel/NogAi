"""Videoya alt başlık şeridi ekler

Kullanım: python kodlar/01-video/video_yazi.py [video] [yazi]
  video: varsayılan ornek/video.mp4
  yazi: varsayılan Ayşe Yılmaz - Sunucu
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
video = A(1, "ornek/video.mp4"); yazi = A(2, "Ayşe Yılmaz - Sunucu")
f = yazitipi(26); g = int(f.getlength(yazi)) + 40; r = Image.new("RGBA", (g, 50), (20, 60, 130, 220)); ImageDraw.Draw(r).text((20, 25), yazi, font=f, fill="white", anchor="lm"); r.save("cikti/serit.png")
ff("-i", video, "-i", "cikti/serit.png", "-filter_complex", "overlay=x='min(20,-w+t*600)':y=H-h-30", "cikti/yazili.mp4")
