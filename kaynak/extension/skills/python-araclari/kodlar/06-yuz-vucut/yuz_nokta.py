"""Yüzde 478 nokta bulur

Kullanım: python kodlar/06-yuz-vucut/yuz_nokta.py [resim] [model]
  resim: varsayılan ornek/yuz.jpg
  model: varsayılan face_landmarker.task
Kurulum: pip install mediapipe opencv-python
Gerekir: model dosyası (face_landmarker.task)
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import cv2, mediapipe as mp
from mediapipe.tasks.python import BaseOptions, vision
resim = A(1, "ornek/yuz.jpg"); model = A(2, "face_landmarker.task"); k = cv2.imread(resim); h, g = k.shape[:2]
with vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(base_options=BaseOptions(model_asset_path=model))) as t:
    for y in t.detect(mp.Image.create_from_file(resim)).face_landmarks:
        for n in y: cv2.circle(k, (int(n.x * g), int(n.y * h)), 1, (0, 255, 0), -1)
cv2.imwrite("cikti/yuz_nokta.jpg", k)
