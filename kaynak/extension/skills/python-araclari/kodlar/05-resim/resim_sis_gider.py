"""Sisli görüntüyü açar

Kullanım: python kodlar/05-resim/resim_sis_gider.py [resim]
  resim: varsayılan ornek/manzara.jpg
Kurulum: pip install opencv-python numpy
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import cv2, numpy as np
resim = A(1, "ornek/manzara.jpg"); k = cv2.imread(resim) / 255; d = cv2.erode(k.min(2), np.ones((15, 15))); a = k[d >= np.quantile(d, .999)].mean(0); t = np.clip(1 - .9 * cv2.GaussianBlur(d / a.max(), (0, 0), 12), .25, 1)[..., None]
cv2.imwrite("cikti/sissiz.jpg", (np.clip((k - a) / t + a, 0, 1) * 255).astype(np.uint8))
