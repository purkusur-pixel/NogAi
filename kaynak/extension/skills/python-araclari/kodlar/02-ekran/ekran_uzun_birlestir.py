"""Üst üste binen kaydırma görüntülerini tek uzun resim yapar

Kullanım: python kodlar/02-ekran/ekran_uzun_birlestir.py
Kurulum: pip install opencv-python numpy
"""
import os, sys
os.makedirs("cikti", exist_ok=True)

import cv2, numpy as np
r = [cv2.imread(p) for p in sys.argv[1:]]
if not r: b = cv2.imread("ornek/belge.png"); r = [b[:500], b[400:900], b[800:]]
son = r[0]
for y in r[1:]:
    e = cv2.matchTemplate(son[-min(len(son), len(y)):], y[:60], cv2.TM_CCOEFF_NORMED); n = np.unravel_index(e.argmax(), e.shape)[0]
    son = np.vstack([son[:len(son) - min(len(son), len(y)) + n], y])
cv2.imwrite("cikti/uzun.png", son); print(son.shape)
