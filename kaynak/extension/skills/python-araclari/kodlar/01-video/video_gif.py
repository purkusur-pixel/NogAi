"""Videodan kaliteli GIF yapar

Kullanım: python kodlar/01-video/video_gif.py [video] [sure]
  video: varsayılan ornek/video.mp4
  sure: varsayılan 2
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

def ff(*a):
    """ffmpeg'i sessizce çalıştırır"""
    import subprocess
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *map(str, a)], check=True)


video = A(1, "ornek/video.mp4"); sure = A(2, "2")
ff("-t", sure, "-i", video, "-vf", "fps=12,scale=360:-1,split[a][b];[a]palettegen[p];[b][p]paletteuse", "cikti/video.gif")
