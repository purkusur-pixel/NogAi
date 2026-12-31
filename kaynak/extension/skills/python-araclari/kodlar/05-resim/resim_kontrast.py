"""Kontrastı bölgesel olarak düzeltir (CLAHE)

Kullanım: python kodlar/05-resim/resim_kontrast.py [resim]
  resim: varsayılan ornek/manzara.jpg
Kurulum: pip install opencv-python
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import cv2
resim = A(1, "ornek/manzara.jpg"); l = cv2.cvtColor(cv2.imread(resim), cv2.COLOR_BGR2LAB); l[..., 0] = cv2.createCLAHE(2.5, (8, 8)).apply(l[..., 0].copy()); cv2.imwrite("cikti/kontrast.jpg", cv2.cvtColor(l, cv2.COLOR_LAB2BGR))
