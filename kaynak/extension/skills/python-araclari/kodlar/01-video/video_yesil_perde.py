"""Yeşil perdeyi silip arkaya resim koyar

Kullanım: python kodlar/01-video/video_yesil_perde.py [video] [arka]
  video: varsayılan ornek/yesil.mp4
  arka: varsayılan ornek/manzara.jpg
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

def ff(*a):
    """ffmpeg'i sessizce çalıştırır"""
    import subprocess
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *map(str, a)], check=True)


video = A(1, "ornek/yesil.mp4"); arka = A(2, "ornek/manzara.jpg")
ff("-loop", "1", "-i", arka, "-i", video, "-filter_complex", "[0:v]scale=640:360[a];[1:v]scale=640:360,chromakey=0x00ff00:0.15:0.05[o];[a][o]overlay=shortest=1", "-pix_fmt", "yuv420p", "cikti/yesilsiz.mp4")
