"""Yalnızca hareket olunca kamerayı kaydeder

Kullanım: python kodlar/07-takip/takip_hareketli_kayit.py [kaynak]
  kaynak: varsayılan 0
Kurulum: pip install opencv-python
Gerekir: kamera
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import cv2, time
kaynak = A(1, "0"); v = cv2.VideoCapture(int(kaynak) if kaynak.isdigit() else kaynak); b = cv2.createBackgroundSubtractorMOG2(detectShadows=False); w = None; son = 0; bas = time.time()
while v.isOpened():
    ok, k = v.read()
    if not ok: break
    if (b.apply(k) > 0).mean() > .02 and time.time() - bas > 3: son = time.time()
    if time.time() - son < 5:
        w = w or cv2.VideoWriter(time.strftime("cikti/hareket_%H%M%S.mp4"), cv2.VideoWriter_fourcc(*"mp4v"), 20, k.shape[1::-1]); w.write(k)
    elif w: w.release(); w = None
