"""Daireleri bulup işaretler

Kullanım: python kodlar/05-resim/resim_daire_bul.py [resim]
  resim: varsayılan ornek/nesne.png
Kurulum: pip install opencv-python
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import cv2
resim = A(1, "ornek/nesne.png"); k = cv2.imread(resim); c = cv2.HoughCircles(cv2.medianBlur(cv2.cvtColor(k, cv2.COLOR_BGR2GRAY), 5), cv2.HOUGH_GRADIENT, 1.2, 40, param1=120, param2=32, minRadius=12, maxRadius=60)
for x, y, r in ([] if c is None else c.reshape(-1, 3).astype(int).tolist()): cv2.circle(k, (x, y), r, (0, 0, 255), 2)
print("Daire:", 0 if c is None else c.size // 3); cv2.imwrite("cikti/daireler.png", k)
