"""Havada parmakla çizim yaptırır (kara tahta)

Kullanım: python kodlar/06-yuz-vucut/el_hava_cizim.py
Kurulum: pip install mediapipe opencv-python numpy
Gerekir: kamera, model dosyası (hand_landmarker.task)
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import cv2, mediapipe as mp, numpy as np
from mediapipe.tasks.python import BaseOptions, vision
v = cv2.VideoCapture(0); tahta = son = None
with vision.HandLandmarker.create_from_options(vision.HandLandmarkerOptions(base_options=BaseOptions(model_asset_path=A(1, "hand_landmarker.task")))) as t:
    while v.isOpened():
        ok, k = v.read()
        if not ok: break
        k = cv2.flip(k, 1); h, g = k.shape[:2]; tahta = np.zeros_like(k) if tahta is None else tahta
        r = t.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(k, cv2.COLOR_BGR2RGB))).hand_landmarks
        if r and r[0][8].y < r[0][6].y and r[0][12].y > r[0][10].y:  # yalnızca işaret parmağı açık
            p = (int(r[0][8].x * g), int(r[0][8].y * h)); cv2.line(tahta, son or p, p, (255, 255, 255), 6); son = p
        else: son = None
        cv2.imshow("Tahta (c temizle, q cik)", cv2.add(k // 2, tahta)); tus = cv2.waitKey(1)
        if tus == ord("c"): tahta = None
        if tus == ord("q"): cv2.imwrite("cikti/tahta.png", 255 - tahta); break
