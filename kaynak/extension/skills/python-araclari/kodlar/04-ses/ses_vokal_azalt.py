"""Ortadaki vokali kısıp karaoke altyapısı çıkarır (stereo kayıtlarda)

Kullanım: python kodlar/04-ses/ses_vokal_azalt.py [ses]
  ses: varsayılan ornek/video.mp4
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

def ff(*a):
    """ffmpeg'i sessizce çalıştırır"""
    import subprocess
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *map(str, a)], check=True)


ses = A(1, "ornek/video.mp4"); ff("-i", ses, "-vn", "-af", "aformat=channel_layouts=stereo,pan=stereo|c0=c0-0.9*c1|c1=c1-0.9*c0", "cikti/karaoke.wav")
