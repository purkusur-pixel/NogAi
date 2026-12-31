"""Rastgele pentatonik melodi besteler

Kullanım: python kodlar/04-ses/ses_melodi_uret.py [sn]
  sn: varsayılan 8
Kurulum: pip install numpy soundfile
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import numpy as np, soundfile as sf
sn = int(A(1, "8")); r = np.random.default_rng(int(A(2, "7"))); sr = 44100; t = np.arange(sr // 2) / sr
g = np.concatenate([np.sin(2 * np.pi * r.choice([262, 294, 330, 392, 440, 523]) * t) * np.exp(-4 * t) for _ in range(sn * 2)]); sf.write("cikti/melodi.wav", g * .5, sr)
