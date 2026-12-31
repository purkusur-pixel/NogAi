"""Köşeye logo koyar

Kullanım: python kodlar/01-video/video_logo.py [video] [logo]
  video: varsayılan ornek/video.mp4
  logo: varsayılan ornek/logo.png
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

def ff(*a):
    """ffmpeg'i sessizce çalıştırır"""
    import subprocess
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *map(str, a)], check=True)


video = A(1, "ornek/video.mp4"); logo = A(2, "ornek/logo.png")
ff("-i", video, "-i", logo, "-filter_complex", "overlay=W-w-20:20", "cikti/logolu.mp4")
