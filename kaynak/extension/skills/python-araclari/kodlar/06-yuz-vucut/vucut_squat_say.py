"""Videodaki squat tekrarlarını sayar

Kullanım: python kodlar/06-yuz-vucut/vucut_squat_say.py
Kurulum: pip install mediapipe opencv-python numpy
Gerekir: model dosyası (pose_landmarker.task)
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import cv2, mediapipe as mp, numpy as np
from mediapipe.tasks.python import BaseOptions, vision
v = cv2.VideoCapture(A(1, "spor.mp4")); n = 0; asagi = False
with vision.PoseLandmarker.create_from_options(vision.PoseLandmarkerOptions(base_options=BaseOptions(model_asset_path=A(2, "pose_landmarker.task")))) as t:
    while True:
        ok, k = v.read()
        if not ok: break
        r = t.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(k, cv2.COLOR_BGR2RGB))).pose_landmarks
        if not r or min(r[0][i].visibility for i in (23, 25, 27)) < .6: continue  # bacak görünmüyorsa sayma
        a, b, c = [np.array([r[0][i].x, r[0][i].y]) for i in (23, 25, 27)]; x, y = a - b, c - b; aci = np.degrees(np.arccos(x @ y / np.linalg.norm(x) / np.linalg.norm(y)))
        if aci < 100: asagi = True
        elif aci > 160 and asagi: asagi = False; n += 1
print("Squat:", n)
