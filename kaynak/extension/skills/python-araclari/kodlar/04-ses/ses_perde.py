"""Süreyi bozmadan sesi inceltir veya kalınlaştırır

Kullanım: python kodlar/04-ses/ses_perde.py [ses] [yarim]
  ses: varsayılan ornek/konusma.wav
  yarim: varsayılan 3
Kurulum: pip install librosa soundfile
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import librosa, soundfile as sf
ses = A(1, "ornek/konusma.wav"); yarim = float(A(2, "3")); y, sr = librosa.load(ses, sr=None); sf.write("cikti/perde.wav", librosa.effects.pitch_shift(y, sr=sr, n_steps=yarim), sr)
