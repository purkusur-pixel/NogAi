"""Vücut eklemlerini bulup çizer

Kullanım: python kodlar/06-yuz-vucut/vucut_durus.py [resim]
  resim: varsayılan ornek/yuz.jpg
Kurulum: pip install mediapipe opencv-python
Gerekir: model dosyası (pose_landmarker.task)
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import cv2, mediapipe as mp
from mediapipe.tasks.python import BaseOptions, vision
resim = A(1, "ornek/yuz.jpg"); k = cv2.imread(resim); h, g = k.shape[:2]
with vision.PoseLandmarker.create_from_options(vision.PoseLandmarkerOptions(base_options=BaseOptions(model_asset_path=A(2, "pose_landmarker.task")))) as t:
    for p in t.detect(mp.Image.create_from_file(resim)).pose_landmarks:
        for a, b in [(11, 12), (11, 13), (13, 15), (12, 14), (14, 16), (11, 23), (12, 24), (23, 24), (23, 25), (25, 27), (24, 26), (26, 28)]: cv2.line(k, (int(p[a].x * g), int(p[a].y * h)), (int(p[b].x * g), int(p[b].y * h)), (0, 255, 0), 3)
cv2.imwrite("cikti/durus.jpg", k)
