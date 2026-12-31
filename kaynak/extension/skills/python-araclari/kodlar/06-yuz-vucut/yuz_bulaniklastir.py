"""Resimdeki yüzleri bulanıklaştırır

Kullanım: python kodlar/06-yuz-vucut/yuz_bulaniklastir.py [resim]
  resim: varsayılan ornek/yuz.jpg
Kurulum: pip install opencv-python
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import cv2
resim = A(1, "ornek/yuz.jpg"); k = cv2.imread(resim)
for x, y, g, h in cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml").detectMultiScale(cv2.cvtColor(k, cv2.COLOR_BGR2GRAY), 1.1, 6): k[y:y + h, x:x + g] = cv2.GaussianBlur(k[y:y + h, x:x + g], (0, 0), g / 8)
cv2.imwrite("cikti/yuz_bulanik.jpg", k)
