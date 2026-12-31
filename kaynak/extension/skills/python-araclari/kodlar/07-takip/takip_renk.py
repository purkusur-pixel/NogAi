"""Renge göre nesneyi takip edip izini çizer

Kullanım: python kodlar/07-takip/takip_renk.py [video]
  video: varsayılan ornek/video.mp4
Kurulum: pip install opencv-python numpy
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import cv2, numpy as np
video = A(1, "ornek/video.mp4"); a = [int(x) for x in A(2, "0,180,180").split(",")]; u = [int(x) for x in A(3, "8,255,255").split(",")]; v = cv2.VideoCapture(video); iz = []; k0 = None
while True:
    ok, k = v.read()
    if not ok: break
    k0 = k; c = cv2.findContours(cv2.inRange(cv2.cvtColor(k, cv2.COLOR_BGR2HSV), np.array(a), np.array(u)), 0, 2)[-2]
    if c: b = max(c, key=cv2.contourArea); (x, y), r = cv2.minEnclosingCircle(b); iz.append((int(x), int(y)))
for p, q in zip(iz, iz[1:]): cv2.line(k0, p, q, (0, 255, 255), 3)
cv2.imwrite("cikti/iz.png", k0); print(len(iz), "karede bulundu")
