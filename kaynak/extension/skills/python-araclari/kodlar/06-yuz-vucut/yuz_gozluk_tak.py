"""Yüze çizim gözlük takar

Kullanım: python kodlar/06-yuz-vucut/yuz_gozluk_tak.py [resim]
  resim: varsayılan ornek/yuz.jpg
Kurulum: pip install opencv-python
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import cv2
resim = A(1, "ornek/yuz.jpg"); k = cv2.imread(resim)
for x, y, g, h in cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml").detectMultiScale(cv2.cvtColor(k, cv2.COLOR_BGR2GRAY), 1.1, 6):
    m = y + int(h * .4); r = int(g * .17); a, b = (x + int(g * .3), m), (x + int(g * .7), m)
    for c in (a, b): cv2.circle(k, c, r, (30, 30, 30), 6, cv2.LINE_AA)
    cv2.line(k, (a[0] + r, m), (b[0] - r, m), (30, 30, 30), 6)
cv2.imwrite("cikti/gozluklu.jpg", k)
