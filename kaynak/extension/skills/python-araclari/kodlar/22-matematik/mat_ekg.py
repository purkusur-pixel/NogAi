"""EKG sinyalinden nabız bulur

Kullanım: python kodlar/22-matematik/mat_ekg.py [dosya]
  dosya: varsayılan (boş)
Kurulum: pip install scipy numpy
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import numpy as np
from scipy.signal import find_peaks
dosya = A(1, ""); fs = 250; t = np.arange(0, 10, 1 / fs); y = np.loadtxt(dosya) if dosya else sum(np.exp(-((t - k) ** 2) / .0004) for k in np.arange(.5, 10, .8)) + np.random.default_rng(0).normal(0, .05, len(t)); p, _ = find_peaks(y, height=.5 * y.max(), distance=fs * .3); print(f"Nabız: {60 / np.diff(p).mean() * fs:.0f} (eğitim amaçlıdır, tıbbi ölçüm değildir)")
