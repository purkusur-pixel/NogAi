"""Videoyu hedef boyuta (MB) sığdırır

Kullanım: python kodlar/01-video/video_sikistir.py [video] [mb]
  video: varsayılan ornek/video.mp4
  mb: varsayılan 1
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


video = A(1, "ornek/video.mp4"); mb = float(A(2, "1"))
bit = max(int(mb * 8e6 / sure_bul(video)) - 96000, 50000)
ff("-i", video, "-b:v", bit, "-maxrate", bit, "-bufsize", bit * 2, "-b:a", "96k", "cikti/kucuk.mp4"); print(os.path.getsize("cikti/kucuk.mp4") / 1e6, "MB")
