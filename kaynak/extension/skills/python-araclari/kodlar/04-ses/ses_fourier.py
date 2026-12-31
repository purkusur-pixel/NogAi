"""Fourier dönüşümüyle baskın frekansları bulur ve çizer

Kullanım: python kodlar/04-ses/ses_fourier.py [ses]
  ses: varsayılan ornek/gurultulu.wav
Kurulum: pip install numpy soundfile matplotlib
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import matplotlib.pyplot as plt, numpy as np, soundfile as sf
ses = A(1, "ornek/gurultulu.wav"); y, sr = sf.read(ses); y = y if y.ndim == 1 else y.mean(1)
g = np.abs(np.fft.rfft(y * np.hanning(len(y)))); f = np.fft.rfftfreq(len(y), 1 / sr); s = []
for i in g.argsort()[::-1]:
    if all(abs(f[i] - x) > 10 for x in s): s.append(f[i])
    if len(s) == 5: break
print("Baskın frekanslar (Hz):", [round(float(x)) for x in s]); plt.semilogy(f, g + 1e-6); plt.xlabel("Frekans (Hz)"); plt.ylabel("Genlik"); plt.savefig("cikti/fourier.png")
