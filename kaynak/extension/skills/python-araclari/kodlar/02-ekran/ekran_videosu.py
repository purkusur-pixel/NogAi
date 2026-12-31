"""Ekranı videoya çeker

Kullanım: python kodlar/02-ekran/ekran_videosu.py [sure] [fps]
  sure: varsayılan 5
  fps: varsayılan 10
Kurulum: pip install mss opencv-python numpy
Gerekir: ekran
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import cv2, mss, numpy as np, time
sure = float(A(1, "5")); fps = int(A(2, "10"))
with mss.mss() as s:
    m = s.monitors[1]; ilk = np.array(s.grab(m)); v = cv2.VideoWriter("cikti/ekran.mp4", cv2.VideoWriter_fourcc(*"mp4v"), fps, (ilk.shape[1], ilk.shape[0]))
    t0 = time.time()
    for i in range(int(sure * fps)):
        v.write(cv2.cvtColor(np.array(s.grab(m)), cv2.COLOR_BGRA2BGR)); time.sleep(max(0, t0 + (i + 1) / fps - time.time()))
    v.release()
