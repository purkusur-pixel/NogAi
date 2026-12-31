"""Şarkının temposunu bulur

Kullanım: python kodlar/04-ses/ses_tempo.py [ses]
  ses: varsayılan ornek/muzik.wav
Kurulum: pip install librosa
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import librosa, numpy as np
ses = A(1, "ornek/muzik.wav"); y, sr = librosa.load(ses); print("BPM:", round(float(np.atleast_1d(librosa.beat.beat_track(y=y, sr=sr)[0])[0])))
