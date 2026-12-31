"""Alçak, yüksek veya bant geçiren filtre uygular

Kullanım: python kodlar/04-ses/ses_filtre.py [ses] [tur] [f1] [f2]
  ses: varsayılan ornek/gurultulu.wav
  tur: varsayılan bant
  f1: varsayılan 300
  f2: varsayılan 600
Kurulum: pip install scipy soundfile
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import soundfile as sf
from scipy.signal import butter, sosfiltfilt
ses = A(1, "ornek/gurultulu.wav"); tur = A(2, "bant"); f1 = float(A(3, "300")); f2 = float(A(4, "600")); y, sr = sf.read(ses)
sos = butter(4, {"alcak": f1, "yuksek": f1, "bant": [f1, f2]}[tur], {"alcak": "low", "yuksek": "high", "bant": "band"}[tur], fs=sr, output="sos"); sf.write("cikti/filtreli.wav", sosfiltfilt(sos, y, axis=0), sr)
