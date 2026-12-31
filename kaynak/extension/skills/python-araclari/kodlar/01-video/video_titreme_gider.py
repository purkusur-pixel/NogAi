"""Titreyen görüntüyü dengeler

Kullanım: python kodlar/01-video/video_titreme_gider.py [video]
  video: varsayılan ornek/video.mp4
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

def ff(*a):
    """ffmpeg'i sessizce çalıştırır"""
    import subprocess
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *map(str, a)], check=True)


video = A(1, "ornek/video.mp4")
ff("-i", video, "-vf", "deshake=rx=32:ry=32", "cikti/sabit.mp4")
