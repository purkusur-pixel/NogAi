"""Hareketin yoğun olduğu yerleri renklendirir

Kullanım: python kodlar/07-takip/takip_isi_haritasi.py [video]
  video: varsayılan ornek/video.mp4
Kurulum: pip install opencv-python numpy
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import cv2, numpy as np
video = A(1, "ornek/video.mp4"); v = cv2.VideoCapture(video); b = cv2.createBackgroundSubtractorMOG2(detectShadows=False); t = 0; son = None; i = 0
while True:
    ok, k = v.read()
    if not ok: break
    m = b.apply(k); son = k; i += 1
    if i > 5: t = t + (m > 0).astype(np.float32)
n = cv2.normalize(cv2.GaussianBlur(t, (0, 0), 15), None, 0, 255, cv2.NORM_MINMAX).astype(np.uint8); cv2.imwrite("cikti/isi.jpg", cv2.addWeighted(son, .5, cv2.applyColorMap(n, cv2.COLORMAP_JET), .5, 0))
