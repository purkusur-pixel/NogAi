"""Yüzü ortalayıp vesikalık oranında kırpar

Kullanım: python kodlar/06-yuz-vucut/yuz_vesikalik.py [resim]
  resim: varsayılan ornek/yuz.jpg
Kurulum: pip install opencv-python
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import cv2
resim = A(1, "ornek/yuz.jpg"); k = cv2.imread(resim); x, y, g, h = max(cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml").detectMultiScale(cv2.cvtColor(k, cv2.COLOR_BGR2GRAY), 1.1, 6), key=lambda r: r[2])
e = min(int(g * 1.9), k.shape[1]); b = min(int(e * 1.2), k.shape[0]); e = int(b / 1.2); x0 = min(max(x + g // 2 - e // 2, 0), k.shape[1] - e); y0 = min(max(y + h // 2 - b // 2, 0), k.shape[0] - b); cv2.imwrite("cikti/vesikalik.jpg", cv2.resize(k[y0:y0 + b, x0:x0 + e], (500, 600)))
