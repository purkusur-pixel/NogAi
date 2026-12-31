"""Ses biçimini çevirir

Kullanım: python kodlar/04-ses/ses_cevir.py [ses] [uzanti]
  ses: varsayılan ornek/muzik.wav
  uzanti: varsayılan mp3
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

def ff(*a):
    """ffmpeg'i sessizce çalıştırır"""
    import subprocess
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *map(str, a)], check=True)


ses = A(1, "ornek/muzik.wav"); uzanti = A(2, "mp3"); ff("-i", ses, f"cikti/cevrilen.{uzanti}")
