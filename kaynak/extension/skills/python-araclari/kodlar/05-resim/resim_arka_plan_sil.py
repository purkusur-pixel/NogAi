"""Ortadaki nesnenin arka planını siler (GrabCut)

Kullanım: python kodlar/05-resim/resim_arka_plan_sil.py [resim]
  resim: varsayılan ornek/yuz.jpg
Kurulum: pip install opencv-python numpy
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import cv2, numpy as np
resim = A(1, "ornek/yuz.jpg"); k = cv2.imread(resim); h, g = k.shape[:2]; m = np.zeros((h, g), np.uint8)
cv2.grabCut(k, m, (g // 12, h // 40, g * 5 // 6, h * 39 // 40), np.zeros((1, 65)), np.zeros((1, 65)), 5, cv2.GC_INIT_WITH_RECT)
cv2.imwrite("cikti/arkaplansiz.png", np.dstack([k, np.where((m == 1) | (m == 3), 255, 0).astype(np.uint8)]))
