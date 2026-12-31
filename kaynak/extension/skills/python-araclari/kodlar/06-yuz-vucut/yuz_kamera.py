"""Kamerada yüzleri canlı takip eder (q ile çıkış)

Kullanım: python kodlar/06-yuz-vucut/yuz_kamera.py
Kurulum: pip install opencv-python
Gerekir: kamera
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import cv2
v = cv2.VideoCapture(int(A(1, "0"))); c = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
while v.isOpened():
    ok, k = v.read()
    if not ok: break
    for x, y, g, h in c.detectMultiScale(cv2.cvtColor(k, cv2.COLOR_BGR2GRAY), 1.2, 5): cv2.rectangle(k, (x, y), (x + g, y + h), (0, 255, 0), 2)
    cv2.imshow("Yuz takibi", k)
    if cv2.waitKey(1) == ord("q"): break
