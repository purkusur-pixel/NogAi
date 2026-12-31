"""Sahne değişen anları bulur

Kullanım: python kodlar/01-video/video_sahne_bul.py [video]
  video: varsayılan ornek/video.mp4
Kurulum: pip install opencv-python
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import cv2
video = A(1, "ornek/video.mp4"); v = cv2.VideoCapture(video); fps = v.get(cv2.CAP_PROP_FPS); onceki = None; i = 0
while True:
    ok, k = v.read()
    if not ok: break
    h = cv2.calcHist([cv2.cvtColor(k, cv2.COLOR_BGR2HSV)], [0, 1], None, [30, 32], [0, 180, 0, 256]); cv2.normalize(h, h)
    if onceki is not None and cv2.compareHist(onceki, h, cv2.HISTCMP_CORREL) < 0.7: print(f"Yeni sahne: {i / fps:.2f} sn")
    onceki = h; i += 1
