"""Telefon tuş seslerinden (DTMF) numarayı bulur

Kullanım: python kodlar/04-ses/ses_tus_coz.py [ses]
  ses: varsayılan ornek/tus.wav
Kurulum: pip install numpy soundfile
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import numpy as np, soundfile as sf
ses = A(1, "ornek/tus.wav"); y, sr = sf.read(ses); T = "123A456B789C*0#D"; S, U = [697, 770, 852, 941], [1209, 1336, 1477, 1633]; n = sr // 25; cik = []
for i in range(0, len(y) - n, n):
    p = y[i:i + n]; g = lambda f: abs(np.dot(p, np.exp(-2j * np.pi * f * np.arange(n) / sr))); a, b = [g(f) for f in S], [g(f) for f in U]
    k = T[int(np.argmax(a)) * 4 + int(np.argmax(b))] if min(max(a), max(b)) > n * .08 else None
    if not cik or cik[-1] != k: cik.append(k)
print("Tuşlar:", "".join(k for k in cik if k))
