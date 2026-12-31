"""Resmi büyütüp keskinleştirir

Kullanım: python kodlar/05-resim/resim_buyut.py [resim] [kat]
  resim: varsayılan ornek/manzara.jpg
  kat: varsayılan 2
Kurulum: pip install opencv-python
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import cv2
resim = A(1, "ornek/manzara.jpg"); kat = float(A(2, "2")); b = cv2.resize(cv2.imread(resim), None, fx=kat, fy=kat, interpolation=cv2.INTER_LANCZOS4); cv2.imwrite("cikti/buyuk.jpg", cv2.addWeighted(b, 1.5, cv2.GaussianBlur(b, (0, 0), 2), -.5, 0))
