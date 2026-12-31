"""İki video arasına kayma geçişi koyar

Kullanım: python kodlar/01-video/video_gecis.py [bir] [iki] [tur]
  bir: varsayılan ornek/video.mp4
  iki: varsayılan ornek/video2.mp4
  tur: varsayılan slideleft
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

def ff(*a):
    """ffmpeg'i sessizce çalıştırır"""
    import subprocess
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *map(str, a)], check=True)


def sure_bul(dosya):
    """Ses/video süresi (saniye)"""
    import subprocess
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", dosya]))


bir = A(1, "ornek/video.mp4"); iki = A(2, "ornek/video2.mp4"); tur = A(3, "slideleft")
o = "scale=1280:720,setsar=1,fps=25,format=yuv420p,settb=AVTB"
ff("-i", bir, "-i", iki, "-filter_complex", f"[0:v]{o}[a];[1:v]{o}[b];[a][b]xfade=transition={tur}:duration=1:offset={sure_bul(bir) - 1.2}[v]", "-map", "[v]", "cikti/gecisli.mp4")
