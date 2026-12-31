"""Sanal çizgiden geçen nesneleri sayar

Kullanım: python kodlar/07-takip/takip_cizgi_say.py [video] [cizgi]
  video: varsayılan ornek/video.mp4
  cizgi: varsayılan 0.65
Kurulum: pip install opencv-python
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import cv2
video = A(1, "ornek/video.mp4"); cizgi = float(A(2, "0.65")); v = cv2.VideoCapture(video); X = v.get(3) * cizgi + .3; b = cv2.createBackgroundSubtractorMOG2(detectShadows=False); onceki = []; n = 0
while True:
    ok, k = v.read()
    if not ok: break
    m = cv2.morphologyEx(b.apply(k), cv2.MORPH_CLOSE, cv2.getStructuringElement(2, (15, 15))); y = [(x + g / 2, t + h / 2) for x, t, g, h in map(cv2.boundingRect, cv2.findContours(m, 0, 2)[-2]) if 300 < g * h < m.size / 4]
    for p in y:
        e = min(onceki, key=lambda q: abs(q[0] - p[0]) + abs(q[1] - p[1]), default=None)
        if e and abs(e[0] - p[0]) + abs(e[1] - p[1]) < 50 and (e[0] - X) * (p[0] - X) < 0: n += 1
    onceki = y
print("Geçiş:", n)
