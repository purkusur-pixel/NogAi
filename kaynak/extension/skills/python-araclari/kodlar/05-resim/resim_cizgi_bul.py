"""Düz çizgileri bulur

Kullanım: python kodlar/05-resim/resim_cizgi_bul.py [resim]
  resim: varsayılan ornek/belge.png
Kurulum: pip install opencv-python numpy
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import cv2, numpy as np
resim = A(1, "ornek/belge.png"); k = cv2.imread(resim); c = cv2.HoughLinesP(cv2.Canny(k, 50, 150), 1, np.pi / 180, 120, minLineLength=150, maxLineGap=8)
for x1, y1, x2, y2 in ([] if c is None else c.reshape(-1, 4).tolist()): cv2.line(k, (x1, y1), (x2, y2), (0, 0, 255), 3)
cv2.imwrite("cikti/cizgiler.png", k)
