"""İki videoyu uç uca ekler

Kullanım: python kodlar/01-video/video_birlestir.py [bir] [iki]
  bir: varsayılan ornek/video.mp4
  iki: varsayılan ornek/video2.mp4
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

def ff(*a):
    """ffmpeg'i sessizce çalıştırır"""
    import subprocess
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *map(str, a)], check=True)


bir = A(1, "ornek/video.mp4"); iki = A(2, "ornek/video2.mp4")
f = "".join(f"[{i}:v]scale=1280:720:force_original_aspect_ratio=decrease,pad=1280:720:-1:-1,setsar=1,fps=30[v{i}];" for i in (0, 1))
ff("-i", bir, "-i", iki, "-filter_complex", f + "[v0][0:a][v1][1:a]concat=n=2:v=1:a=1[v][a]", "-map", "[v]", "-map", "[a]", "cikti/birlesik.mp4")
