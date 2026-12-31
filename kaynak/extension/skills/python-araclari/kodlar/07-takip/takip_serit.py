"""Yol şeritlerini bulur

Kullanım: python kodlar/07-takip/takip_serit.py [resim]
  resim: varsayılan (boş)
Kurulum: pip install opencv-python numpy
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import cv2, numpy as np
resim = A(1, ""); k = cv2.imread(resim) if resim else np.full((400, 640, 3), 70, np.uint8)
if not resim: cv2.line(k, (100, 400), (290, 200), (255, 255, 255), 8); cv2.line(k, (560, 400), (360, 200), (255, 255, 255), 8)
h, g = k.shape[:2]; e = cv2.Canny(k, 80, 160); m = np.zeros_like(e); cv2.fillPoly(m, [np.array([[0, h], [g * 2 // 5, h // 2], [g * 3 // 5, h // 2], [g, h]])], 255); c = cv2.HoughLinesP(e & m, 1, np.pi / 180, 40, minLineLength=60, maxLineGap=40)
for x1, y1, x2, y2 in ([] if c is None else c.reshape(-1, 4).tolist()):
    if abs(y2 - y1) > .4 * abs(x2 - x1): cv2.line(k, (x1, y1), (x2, y2), (0, 255, 0), 5)
cv2.imwrite("cikti/serit.png", k)
