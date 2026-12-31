"""Bulanık fotoğrafları listeler

Kullanım: python kodlar/05-resim/resim_bulanik_ayikla.py [klasor] [esik]
  klasor: varsayılan ornek/fotolar
  esik: varsayılan 100
Kurulum: pip install opencv-python
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import cv2, glob
klasor = A(1, "ornek/fotolar"); esik = float(A(2, "100"))
for p in sorted(glob.glob(klasor + "/*.*")): n = cv2.Laplacian(cv2.imread(p, 0), cv2.CV_64F).var(); print("BULANIK" if n < esik else "net    ", round(n), p)
