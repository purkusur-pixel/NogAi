"""Fotoğrafa çizgi film efekti verir

Kullanım: python kodlar/05-resim/resim_cizgi_film.py [resim]
  resim: varsayılan ornek/yuz.jpg
Kurulum: pip install opencv-python numpy
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import cv2, numpy as np
resim = A(1, "ornek/yuz.jpg"); k = cv2.imread(resim); r = k
for _ in range(4): r = cv2.bilateralFilter(r, 9, 60, 60)
e = cv2.adaptiveThreshold(cv2.medianBlur(cv2.cvtColor(k, cv2.COLOR_BGR2GRAY), 7), 255, 0, 0, 9, 4); cv2.imwrite("cikti/cizgifilm.png", cv2.bitwise_and(r // 32 * 32 + 16, cv2.cvtColor(e, cv2.COLOR_GRAY2BGR)))
