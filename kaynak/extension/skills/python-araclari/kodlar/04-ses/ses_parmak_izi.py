"""Kısa kaydın hangi şarkıya ait olduğunu bulur

Kullanım: python kodlar/04-ses/ses_parmak_izi.py [kisa]
  kisa: varsayılan (boş)
Kurulum: pip install numpy scipy soundfile
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import numpy as np, soundfile as sf
from scipy.signal import spectrogram
def iz(y, sr):
    y = y if y.ndim == 1 else y.mean(1); f, t, s = spectrogram(y, sr, nperseg=2048, noverlap=1024); p = s.argmax(0); return {(int(p[i]), int(p[i + d]), d): i for i in range(len(p) - 8) for d in (2, 4, 8) if p[i] > 0}
arsiv = sys.argv[2:] or ["ornek/muzik.wav", "ornek/konusma.wav"]; kisa = A(1, ""); y, sr = sf.read(kisa or "ornek/muzik.wav"); q = iz(y if kisa else y[sr:sr * 4], sr)
print("En yakın:", max((len(q.keys() & iz(*sf.read(d)).keys()), d) for d in arsiv))
