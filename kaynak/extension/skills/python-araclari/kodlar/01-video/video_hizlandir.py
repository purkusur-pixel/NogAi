"""Videoyu sesiyle hızlandırır (0.5-2 kat)

Kullanım: python kodlar/01-video/video_hizlandir.py [video] [kat]
  video: varsayılan ornek/video.mp4
  kat: varsayılan 1.5
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

def ff(*a):
    """ffmpeg'i sessizce çalıştırır"""
    import subprocess
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *map(str, a)], check=True)


video = A(1, "ornek/video.mp4"); kat = A(2, "1.5")
ff("-i", video, "-filter_complex", f"[0:v]setpts=PTS/{kat}[v];[0:a]atempo={kat}[a]", "-map", "[v]", "-map", "[a]", "cikti/hizli.mp4")
