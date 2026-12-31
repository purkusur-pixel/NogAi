"""Seçilen noktaya yavaşça yakınlaşır

Kullanım: python kodlar/01-video/video_yakinlastir.py [video] [x] [y]
  video: varsayılan ornek/video.mp4
  x: varsayılan 0.3
  y: varsayılan 0.5
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

def ff(*a):
    """ffmpeg'i sessizce çalıştırır"""
    import subprocess
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *map(str, a)], check=True)


video = A(1, "ornek/video.mp4"); x = A(2, "0.3"); y = A(3, "0.5")
ff("-i", video, "-vf", f"zoompan=z='min(1+on*0.01,2)':x='iw*{x}-iw/zoom/2':y='ih*{y}-ih/zoom/2':d=1:s=1280x720:fps=25", "cikti/yakin.mp4")
