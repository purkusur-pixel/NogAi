"""Titreşimden arıza frekansı arar

Kullanım: python kodlar/22-matematik/mat_titresim.py [dosya]
  dosya: varsayılan (boş)
Kurulum: pip install numpy scipy
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import numpy as np
from scipy.signal import find_peaks, welch
dosya = A(1, ""); fs = 1000; t = np.arange(0, 5, 1 / fs); y = np.loadtxt(dosya) if dosya else np.sin(2 * np.pi * 25 * t) + .4 * np.sin(2 * np.pi * 157 * t) + np.random.default_rng(0).normal(0, .3, len(t)); f, g = welch(y, fs, nperseg=2048); p, _ = find_peaks(g, height=g.max() * .02); print("Belirgin frekanslar (Hz):", f[p].round(1).tolist())
