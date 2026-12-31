"""Bas ve tizi ayarlar

Kullanım: python kodlar/04-ses/ses_ekolayzer.py [ses] [bas] [tiz]
  ses: varsayılan ornek/muzik.wav
  bas: varsayılan 6
  tiz: varsayılan -3
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

def ff(*a):
    """ffmpeg'i sessizce çalıştırır"""
    import subprocess
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *map(str, a)], check=True)


ses = A(1, "ornek/muzik.wav"); bas = A(2, "6"); tiz = A(3, "-3"); ff("-i", ses, "-af", f"bass=g={bas},treble=g={tiz}", "cikti/ekolayzer.wav")
