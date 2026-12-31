"""Belgede mavi imza ve kaşeyi bulur

Kullanım: python kodlar/08-yazi-ayirma/yazi_imza_kase_bul.py [resim]
  resim: varsayılan (boş)
Kurulum: pip install opencv-python numpy
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import cv2, numpy as np
resim = A(1, ""); k = cv2.imread(resim or "ornek/belge.png")
if not resim: cv2.ellipse(k, (650, 1010), (110, 45), 10, 0, 330, (180, 60, 20), 5)
m = cv2.dilate(cv2.inRange(cv2.cvtColor(k, cv2.COLOR_BGR2HSV), np.array([95, 70, 40]), np.array([135, 255, 255])), np.ones((15, 15)))
for c in cv2.findContours(m, 0, 2)[-2]: x, y, g, h = cv2.boundingRect(c); print("Mavi mürekkep:", (x, y, g, h)); cv2.imwrite("cikti/imza.png", k[y:y + h, x:x + g])
