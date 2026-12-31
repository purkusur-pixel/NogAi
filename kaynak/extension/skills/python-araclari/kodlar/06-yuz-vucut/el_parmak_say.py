"""Kameraya gösterilen parmakları sayar

Kullanım: python kodlar/06-yuz-vucut/el_parmak_say.py
Kurulum: pip install mediapipe opencv-python
Gerekir: kamera, model dosyası (hand_landmarker.task)
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import cv2, mediapipe as mp
from mediapipe.tasks.python import BaseOptions, vision
v = cv2.VideoCapture(0)
with vision.HandLandmarker.create_from_options(vision.HandLandmarkerOptions(base_options=BaseOptions(model_asset_path=A(1, "hand_landmarker.task")))) as t:
    while v.isOpened():
        ok, k = v.read()
        if not ok: break
        for p in t.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(k, cv2.COLOR_BGR2RGB))).hand_landmarks:
            n = sum(p[u].y < p[u - 2].y for u in (8, 12, 16, 20)) + (abs(p[4].x - p[17].x) > abs(p[3].x - p[17].x)); print("\rParmak:", n, end="")
