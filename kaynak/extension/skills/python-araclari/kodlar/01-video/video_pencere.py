"""Köşede küçük ikinci video gösterir

Kullanım: python kodlar/01-video/video_pencere.py [ana] [kucuk]
  ana: varsayılan ornek/video.mp4
  kucuk: varsayılan ornek/video2.mp4
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

def ff(*a):
    """ffmpeg'i sessizce çalıştırır"""
    import subprocess
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *map(str, a)], check=True)


ana = A(1, "ornek/video.mp4"); kucuk = A(2, "ornek/video2.mp4")
ff("-i", ana, "-i", kucuk, "-filter_complex", "[1:v]scale=iw/3:-2[k];[0:v][k]overlay=W-w-16:H-h-16:eof_action=pass[v]", "-map", "[v]", "-map", "0:a?", "cikti/pencereli.mp4")
