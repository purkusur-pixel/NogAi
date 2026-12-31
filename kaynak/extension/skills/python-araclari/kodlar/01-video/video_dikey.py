"""Yatay videoyu bulanık arka planla dikeye çevirir

Kullanım: python kodlar/01-video/video_dikey.py [video]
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
f = "[0:v]split[a][b];[a]scale=720:1280:force_original_aspect_ratio=increase,crop=720:1280,boxblur=20[z];[b]scale=720:-2[o];[z][o]overlay=(W-w)/2:(H-h)/2"
ff("-i", video, "-filter_complex", f, "cikti/dikey.mp4")
