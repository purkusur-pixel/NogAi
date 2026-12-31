"""İki videoyu yan yana karşılaştırır

Kullanım: python kodlar/01-video/video_yan_yana.py [sol] [sag]
  sol: varsayılan ornek/video.mp4
  sag: varsayılan ornek/video2.mp4
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

def ff(*a):
    """ffmpeg'i sessizce çalıştırır"""
    import subprocess
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *map(str, a)], check=True)


sol = A(1, "ornek/video.mp4"); sag = A(2, "ornek/video2.mp4")
ff("-i", sol, "-i", sag, "-filter_complex", "[0:v]scale=-2:360[a];[1:v]scale=-2:360[b];[a][b]hstack=shortest=1", "cikti/yanyana.mp4")
