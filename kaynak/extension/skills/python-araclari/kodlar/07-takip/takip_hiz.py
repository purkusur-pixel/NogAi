"""Renkli nesnenin hızını tahmin eder

Kullanım: python kodlar/07-takip/takip_hiz.py [video] [piksel_metre]
  video: varsayılan ornek/video.mp4
  piksel_metre: varsayılan 100
Kurulum: pip install opencv-python numpy
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import cv2, numpy as np
video = A(1, "ornek/video.mp4"); piksel_metre = float(A(2, "100")); v = cv2.VideoCapture(video); fps = v.get(5) or 25; p = []
while True:
    ok, k = v.read()
    if not ok: break
    c = cv2.findContours(cv2.inRange(cv2.cvtColor(k, cv2.COLOR_BGR2HSV), np.array([0, 180, 180]), np.array([8, 255, 255])), 0, 2)[-2]
    if c: x, y, g, h = cv2.boundingRect(max(c, key=cv2.contourArea)); p.append((x + g / 2, y + h / 2))
d = np.linalg.norm(np.diff(p, axis=0), axis=1) * fps / piksel_metre; print(f"Ortalama {np.median(d):.2f} m/sn ({np.median(d) * 3.6:.1f} km/sa)")
