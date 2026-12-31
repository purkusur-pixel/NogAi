"""Optik formda işaretli şıkları okur

Kullanım: python kodlar/08-yazi-ayirma/yazi_optik_form.py [resim] [sik]
  resim: varsayılan (boş)
  sik: varsayılan 5
Kurulum: pip install opencv-python numpy
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import cv2, numpy as np
resim = A(1, ""); soru, sik = int(A(2, "5")), int(A(3, "4"))
if not resim:
    f = np.full((60 * soru, 60 * sik), 255, np.uint8)
    for s in range(soru):
        for c in range(sik): cv2.circle(f, (30 + 60 * c, 30 + 60 * s), 20, 0, -1 if c == (s * 3) % sik else 2)
else: f = cv2.imread(resim, 0)  # yalnızca işaretleme alanı kırpılmış olmalı
h, g = f.shape[0] / soru, f.shape[1] / sik
for s in range(soru): d = [(f[int(s * h):int((s + 1) * h), int(c * g):int((c + 1) * g)] < 128).mean() for c in range(sik)]; print(f"{s + 1}. soru:", "ABCDE"[int(np.argmax(d))] if max(d) > .25 else "boş")
