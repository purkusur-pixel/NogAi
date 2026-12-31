"""Meyve rengini olgunluk düzeyine çevirir

Kullanım: python kodlar/14-kucuk-ai/ai_meyve_olgunluk.py [resim]
  resim: varsayılan (boş)
Kurulum: pip install opencv-python numpy
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import cv2, numpy as np
resim = A(1, ""); k = cv2.imread(resim) if resim else np.full((100, 100, 3), (40, 210, 240), np.uint8); h = cv2.cvtColor(k, cv2.COLOR_BGR2HSV); r = np.median(h[..., 0][h[..., 1] > 60]); print("Muz:", "ham" if r > 35 else "olgun" if r > 20 else "çok olgun", f"(renk {r:.0f})")
