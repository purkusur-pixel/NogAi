"""Klasördeki fotoğraflardan geçişli video yapar

Kullanım: python kodlar/01-video/video_slayt_gosterisi.py [klasor] [sure]
  klasor: varsayılan ornek/fotolar
  sure: varsayılan 3
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

def ff(*a):
    """ffmpeg'i sessizce çalıştırır"""
    import subprocess
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *map(str, a)], check=True)


import glob
klasor = A(1, "ornek/fotolar"); sure = float(A(2, "3")); r = sorted(glob.glob(klasor + "/*.jpg"))
g = [x for p in r for x in ("-loop", "1", "-t", sure, "-i", p)]
f = "".join(f"[{i}:v]scale=1280:720:force_original_aspect_ratio=decrease,pad=1280:720:-1:-1,setsar=1,fps=25,format=yuv420p[s{i}];" for i in range(len(r)))
son = "s0"
for i in range(1, len(r)): f += f"[{son}][s{i}]xfade=transition=fade:duration=0.6:offset={i * (sure - 0.6):.2f}[x{i}];"; son = f"x{i}"
ff(*g, "-filter_complex", f.rstrip(";"), "-map", f"[{son}]", "cikti/gosteri.mp4")
