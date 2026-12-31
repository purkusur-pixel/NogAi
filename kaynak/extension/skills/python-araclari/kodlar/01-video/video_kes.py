"""Videodan parça keser

Kullanım: python kodlar/01-video/video_kes.py [video] [bas] [son]
  video: varsayılan ornek/video.mp4
  bas: varsayılan 1
  son: varsayılan 3
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

def ff(*a):
    """ffmpeg'i sessizce çalıştırır"""
    import subprocess
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *map(str, a)], check=True)


video = A(1, "ornek/video.mp4"); bas = A(2, "1"); son = A(3, "3")
ff("-ss", bas, "-to", son, "-i", video, "cikti/kesit.mp4")
