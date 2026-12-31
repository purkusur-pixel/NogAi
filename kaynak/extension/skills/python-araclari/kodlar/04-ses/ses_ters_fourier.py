"""Frekansları eleyip ters Fourier ile sesi yeniden kurar

Kullanım: python kodlar/04-ses/ses_ters_fourier.py [ses] [oran]
  ses: varsayılan ornek/gurultulu.wav
  oran: varsayılan 0.1
Kurulum: pip install numpy soundfile
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import numpy as np, soundfile as sf
ses = A(1, "ornek/gurultulu.wav"); oran = float(A(2, "0.1")); y, sr = sf.read(ses); y = y if y.ndim == 1 else y.mean(1)
F = np.fft.rfft(y); F[np.abs(F) < oran * np.abs(F).max()] = 0; print("Kalan bileşen:", np.count_nonzero(F)); sf.write("cikti/yeniden.wav", np.fft.irfft(F, len(y)), sr)
