"""Dört köşesi verilen belgeyi düz sayfaya çevirir

Kullanım: python kodlar/05-resim/resim_perspektif.py [resim]
  resim: varsayılan ornek/belge.png
Kurulum: pip install opencv-python numpy
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import cv2, numpy as np
resim = A(1, "ornek/belge.png"); k = cv2.imread(resim); p = np.float32([float(v) for v in A(2, "40,60,860,20,880,1080,20,1050").split(",")]).reshape(4, 2); g, h = 850, 1200
cv2.imwrite("cikti/duz.png", cv2.warpPerspective(k, cv2.getPerspectiveTransform(p, np.float32([[0, 0], [g, 0], [g, h], [0, h]])), (g, h)))
