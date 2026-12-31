"""Seçilen anı ağır çekimle tekrar gösterir (replay)

Kullanım: python kodlar/01-video/video_agir_cekim.py [video] [bas] [son]
  video: varsayılan ornek/video.mp4
  bas: varsayılan 1
  son: varsayılan 2
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

def ff(*a):
    """ffmpeg'i sessizce çalıştırır"""
    import subprocess
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *map(str, a)], check=True)


video = A(1, "ornek/video.mp4"); bas = float(A(2, "1")); son = float(A(3, "2"))
f = (f"[0:v]split=3[a][b][c];[a]trim=0:{son},setpts=PTS-STARTPTS[v1];[b]trim={bas}:{son},setpts=3*(PTS-STARTPTS),"
     f"drawbox=0:0:iw:ih:color=red:t=8[v2];[c]trim=start={son},setpts=PTS-STARTPTS[v3];[v1][v2][v3]concat=n=3[v]")
ff("-i", video, "-filter_complex", f, "-map", "[v]", "-an", "cikti/tekrar.mp4")
