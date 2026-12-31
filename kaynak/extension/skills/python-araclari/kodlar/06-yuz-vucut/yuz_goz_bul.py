"""Gözlerin yerini bulur

Kullanım: python kodlar/06-yuz-vucut/yuz_goz_bul.py [resim]
  resim: varsayılan ornek/yuz.jpg
Kurulum: pip install opencv-python
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import cv2
resim = A(1, "ornek/yuz.jpg"); g = cv2.imread(resim, 0); H = cv2.data.haarcascades
for x, y, w, h in cv2.CascadeClassifier(H + "haarcascade_frontalface_default.xml").detectMultiScale(g, 1.1, 6):
    for a, b, c, d in cv2.CascadeClassifier(H + "haarcascade_eye.xml").detectMultiScale(g[y:y + h // 2, x:x + w], 1.1, 5): print("Göz:", (int(x + a + c // 2), int(y + b + d // 2)))
