"""Ses dalgasını resme çizer

Kullanım: python kodlar/04-ses/ses_dalga_ciz.py [ses]
  ses: varsayılan ornek/konusma.wav
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

def ff(*a):
    """ffmpeg'i sessizce çalıştırır"""
    import subprocess
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *map(str, a)], check=True)


ses = A(1, "ornek/konusma.wav"); ff("-i", ses, "-filter_complex", "showwavespic=s=1200x300:colors=#1f5fd0", "-frames:v", "1", "cikti/dalga.png")
