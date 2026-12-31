"""Videoda hareket olan anları bulur

Kullanım: python kodlar/07-takip/takip_hareket.py [video]
  video: varsayılan ornek/video.mp4
Kurulum: pip install opencv-python
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import cv2
video = A(1, "ornek/video.mp4"); v = cv2.VideoCapture(video); b = cv2.createBackgroundSubtractorMOG2(detectShadows=False); fps = v.get(5) or 25; i = 0; acik = False
while True:
    ok, k = v.read()
    if not ok: break
    h = (b.apply(k) > 0).mean() > .01 and i > 5
    if h != acik: print("Hareket başladı:" if h else "Hareket bitti:", round(i / fps, 2), "sn"); acik = h
    i += 1
