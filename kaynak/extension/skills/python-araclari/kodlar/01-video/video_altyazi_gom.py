"""SRT altyazıyı görüntüye gömer

Kullanım: python kodlar/01-video/video_altyazi_gom.py [video] [srt]
  video: varsayılan ornek/video.mp4
  srt: varsayılan ornek/altyazi.srt
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

def ff(*a):
    """ffmpeg'i sessizce çalıştırır"""
    import subprocess
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *map(str, a)], check=True)


video = A(1, "ornek/video.mp4"); srt = A(2, "ornek/altyazi.srt")
ff("-i", video, "-vf", f"subtitles={srt}:force_style='FontSize=22,Outline=2'", "cikti/altyazili.mp4")
