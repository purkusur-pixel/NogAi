"""Resmin üstüne kar yağdırır

Kullanım: python kodlar/10-cizim/cizim_kar.py [resim]
  resim: varsayılan ornek/manzara.jpg
Kurulum: pip install numpy opencv-python
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import cv2, numpy as np
resim = A(1, "ornek/manzara.jpg"); z = cv2.imread(resim); h, g = z.shape[:2]; r = np.random.default_rng(2); p = r.uniform(0, 1, (250, 2)) * (g, h); s = r.integers(1, 4, 250); v = cv2.VideoWriter("cikti/kar.mp4", cv2.VideoWriter_fourcc(*"mp4v"), 25, (g, h))
for i in range(100):
    k = z.copy(); p[:, 1] = (p[:, 1] + s * 1.5) % h; p[:, 0] = (p[:, 0] + np.sin(i / 10 + s)) % g
    for (x, y), b in zip(p.astype(int), s): cv2.circle(k, (int(x), int(y)), int(b), (255, 255, 255), -1, cv2.LINE_AA)
    v.write(k)
v.release()
