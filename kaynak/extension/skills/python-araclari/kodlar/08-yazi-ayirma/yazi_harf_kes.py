"""Harfleri tek tek kesip kaydeder

Kullanım: python kodlar/08-yazi-ayirma/yazi_harf_kes.py [resim]
  resim: varsayılan ornek/belge.png
Kurulum: pip install opencv-python
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import cv2
resim = A(1, "ornek/belge.png"); g = cv2.imread(resim, 0)[130:165]; m = cv2.threshold(g, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)[1]; r = sorted(cv2.boundingRect(c) for c in cv2.findContours(cv2.dilate(m, cv2.getStructuringElement(0, (1, 9))), 0, 2)[-2])
for i, (x, y, w, h) in enumerate(r): cv2.imwrite(f"cikti/harf_{i:02d}.png", cv2.resize(cv2.copyMakeBorder(g[y:y + h, x:x + w], 4, 4, 4, 4, 0, value=255), (32, 48)))
print(len(r), "harf")
