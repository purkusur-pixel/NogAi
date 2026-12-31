"""Melodideki notaları yazar

Kullanım: python kodlar/04-ses/ses_nota.py [ses]
  ses: varsayılan ornek/muzik.wav
Kurulum: pip install librosa
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import librosa, numpy as np
ses = A(1, "ornek/muzik.wav"); y, sr = librosa.load(ses); f, v, _ = librosa.pyin(y, fmin=80, fmax=1000, sr=sr)
n = [librosa.hz_to_note(x) for x in f[v]]; print(" ".join(a for i, a in enumerate(n) if i == 0 or a != n[i - 1]))
