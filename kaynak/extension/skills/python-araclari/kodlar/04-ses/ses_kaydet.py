"""Mikrofondan ses kaydeder

Kullanım: python kodlar/04-ses/ses_kaydet.py [sn]
  sn: varsayılan 5
Kurulum: pip install sounddevice soundfile
Gerekir: mikrofon
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import sounddevice as sd, soundfile as sf
sn = float(A(1, "5")); k = sd.rec(int(sn * 44100), 44100, 1); print("Kayıt..."); sd.wait(); sf.write("cikti/kayit.wav", k, 44100)
