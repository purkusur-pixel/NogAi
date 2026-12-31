"""Belge fotoğrafındaki gölgeyi temizler

Kullanım: python kodlar/05-resim/resim_golge_sil.py [resim]
  resim: varsayılan ornek/belge.png
Kurulum: pip install opencv-python numpy
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import cv2, numpy as np
resim = A(1, "ornek/belge.png"); g = cv2.imread(resim, 0); arka = cv2.medianBlur(cv2.dilate(g, np.ones((15, 15))), 31); cv2.imwrite("cikti/golgesiz.png", cv2.divide(g, arka, scale=255))
