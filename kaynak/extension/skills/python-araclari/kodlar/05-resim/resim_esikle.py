"""Belgeyi temiz siyah beyaza çevirir

Kullanım: python kodlar/05-resim/resim_esikle.py [resim]
  resim: varsayılan ornek/belge.png
Kurulum: pip install opencv-python
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import cv2
resim = A(1, "ornek/belge.png"); cv2.imwrite("cikti/siyahbeyaz.png", cv2.threshold(cv2.imread(resim, 0), 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)[1])
