"""Zamana göre frekans haritası çizer

Kullanım: python kodlar/04-ses/ses_spektrogram.py [ses]
  ses: varsayılan ornek/konusma.wav
Kurulum: pip install librosa matplotlib
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import librosa, librosa.display, matplotlib.pyplot as plt, numpy as np
ses = A(1, "ornek/konusma.wav"); y, sr = librosa.load(ses); librosa.display.specshow(librosa.amplitude_to_db(np.abs(librosa.stft(y)), ref=np.max), sr=sr, x_axis="time", y_axis="log"); plt.colorbar(format="%+2.0f dB"); plt.savefig("cikti/spektrogram.png")
