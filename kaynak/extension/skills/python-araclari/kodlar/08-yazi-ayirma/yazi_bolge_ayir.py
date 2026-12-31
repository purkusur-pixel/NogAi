"""Sayfayı yazı, tablo ve şekil bölgelerine ayırır

Kullanım: python kodlar/08-yazi-ayirma/yazi_bolge_ayir.py [resim]
  resim: varsayılan ornek/belge.png
Kurulum: pip install opencv-python numpy
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import cv2, numpy as np
resim = A(1, "ornek/belge.png"); k = cv2.imread(resim); m = cv2.threshold(cv2.cvtColor(k, 6), 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)[1]; b = cv2.dilate(m, np.ones((15, 35)))
for c in cv2.findContours(b, 0, 2)[-2]:
    x, y, g, h = cv2.boundingRect(c); p = m[y:y + h, x:x + g]; yatay = (p.mean(1) > 180).sum(); dikey = (p.mean(0) > 180).sum()
    if g * h < 1500: continue
    parca = cv2.connectedComponentsWithStats(p)[2][1:]; tur, r = ("TABLO", (200, 0, 0)) if yatay > 5 and dikey > 5 and len(parca) > 10 else ("SEKIL", (0, 0, 220)) if parca[:, 3].max() > 90 else ("YAZI", (0, 150, 0))
    cv2.rectangle(k, (x, y), (x + g, y + h), r, 3); cv2.putText(k, tur, (x, y - 5), 0, .7, r, 2); print(tur, (x, y, g, h))
cv2.imwrite("cikti/bolgeler.png", k)
