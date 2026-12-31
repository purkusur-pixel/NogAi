"""Her N saniyede bir kare kaydeder

Kullanım: python kodlar/01-video/video_kare_cikar.py [video] [n]
  video: varsayılan ornek/video.mp4
  n: varsayılan 2
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

def ff(*a):
    """ffmpeg'i sessizce çalıştırır"""
    import subprocess
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *map(str, a)], check=True)


video = A(1, "ornek/video.mp4"); n = A(2, "2")
ff("-i", video, "-vf", f"fps=1/{n}", "cikti/kare_%03d.jpg")
