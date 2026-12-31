"""Fotoğrafı karakaleme çevirir

Kullanım: python kodlar/05-resim/resim_karakalem.py [resim]
  resim: varsayılan ornek/yuz.jpg
Kurulum: pip install opencv-python
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import cv2
resim = A(1, "ornek/yuz.jpg"); g = cv2.imread(resim, 0); cv2.imwrite("cikti/karakalem.png", cv2.divide(g, 255 - cv2.GaussianBlur(255 - g, (21, 21), 0), scale=256))
