"""Arka plan gürültüsünü azaltır

Kullanım: python kodlar/04-ses/ses_gurultu_temizle.py [ses]
  ses: varsayılan ornek/gurultulu.wav
Kurulum: pip install noisereduce soundfile
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import noisereduce as nr, soundfile as sf
ses = A(1, "ornek/gurultulu.wav"); d, sr = sf.read(ses); sf.write("cikti/temiz.wav", nr.reduce_noise(d.T, sr).T, sr)
