"""Yapraktaki hastalıklı alan oranını ölçer

Kullanım: python kodlar/14-kucuk-ai/ai_bitki_yaprak.py [resim]
  resim: varsayılan (boş)
Kurulum: pip install opencv-python numpy
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import cv2, numpy as np
resim = A(1, ""); k = cv2.imread(resim) if resim else np.full((300, 300, 3), 255, np.uint8)
if not resim: cv2.ellipse(k, (150, 150), (120, 70), 0, 0, 360, (40, 160, 40), -1); cv2.circle(k, (120, 140), 25, (30, 80, 140), -1)
h = cv2.cvtColor(k, cv2.COLOR_BGR2HSV); y = cv2.inRange(h, np.array([35, 40, 40]), np.array([90, 255, 255])); l = cv2.inRange(h, np.array([5, 50, 30]), np.array([34, 255, 220])); print(f"Lekeli alan: %{(l > 0).sum() / max((l > 0).sum() + (y > 0).sum(), 1) * 100:.1f} (ön eleme içindir, teşhis değildir)")
