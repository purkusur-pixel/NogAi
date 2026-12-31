"""Kendi IP kameranı izler ve kare kaydeder

Kullanım: python kodlar/29-donanim/don_ip_kamera.py
Kurulum: pip install opencv-python
Gerekir: IP kamera, KAMERA_ADRES
"""
import os, sys
os.makedirs("cikti", exist_ok=True)

import cv2, time
v = cv2.VideoCapture(os.environ["KAMERA_ADRES"])  # örnek: rtsp://kullanici:parola@192.168.1.20/stream
while v.isOpened():
    ok, k = v.read()
    if not ok: break
    cv2.imshow("Kamera (s kaydet, q cik)", k); t = cv2.waitKey(1)
    if t == ord("s"): cv2.imwrite(time.strftime("cikti/kamera_%H%M%S.jpg"), k)
    if t == ord("q"): break
