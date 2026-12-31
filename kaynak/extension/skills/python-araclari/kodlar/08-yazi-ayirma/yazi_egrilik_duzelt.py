"""Eğri taranmış sayfayı düzeltir

Kullanım: python kodlar/08-yazi-ayirma/yazi_egrilik_duzelt.py [resim]
  resim: varsayılan ornek/egik.png
Kurulum: pip install opencv-python numpy
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import cv2, numpy as np
resim = A(1, "ornek/egik.png"); g = cv2.imread(resim, 0); h, w = g.shape; k = cv2.resize(255 - g, None, fx=.4, fy=.4); K = lambda im, a, z: cv2.warpAffine(im, cv2.getRotationMatrix2D((im.shape[1] / 2, im.shape[0] / 2), a, 1), im.shape[::-1], borderValue=z)
a = max(np.arange(-12, 12.1, .5), key=lambda a: np.var(np.diff(K(k, a, 0).sum(1, dtype=np.float64)))); print("Düzeltilen açı:", a); cv2.imwrite("cikti/duzeltilmis.png", K(g, a, 255))
