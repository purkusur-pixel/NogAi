"""Sayfayı satır satır resimlere böler

Kullanım: python kodlar/08-yazi-ayirma/yazi_satir_bol.py [resim]
  resim: varsayılan ornek/belge.png
Kurulum: pip install opencv-python numpy
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import cv2, numpy as np
resim = A(1, "ornek/belge.png"); g = cv2.imread(resim, 0); d = (g < 128).sum(1) > 0; s = np.flatnonzero(np.diff(np.r_[0, d.astype(int), 0]))
for i, (a, b) in enumerate(p for p in s.reshape(-1, 2).tolist() if p[1] - p[0] > 8): cv2.imwrite(f"cikti/satir_{i:02d}.png", g[max(a - 5, 0):b + 5])
print(i + 1, "satır")
