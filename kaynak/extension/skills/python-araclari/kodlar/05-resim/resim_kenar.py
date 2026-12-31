"""Kenarları çizer (Canny)

Kullanım: python kodlar/05-resim/resim_kenar.py [resim]
  resim: varsayılan ornek/manzara.jpg
Kurulum: pip install opencv-python
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import cv2
resim = A(1, "ornek/manzara.jpg"); cv2.imwrite("cikti/kenar.png", 255 - cv2.Canny(cv2.GaussianBlur(cv2.imread(resim, 0), (5, 5), 0), 60, 160))
