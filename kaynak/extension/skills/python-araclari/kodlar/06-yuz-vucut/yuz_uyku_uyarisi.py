"""Gözler uzun süre kapalıysa uyarır

Kullanım: python kodlar/06-yuz-vucut/yuz_uyku_uyarisi.py
Kurulum: pip install mediapipe opencv-python
Gerekir: kamera, model dosyası (face_landmarker.task)
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import cv2, mediapipe as mp, time
from mediapipe.tasks.python import BaseOptions, vision
O = vision.FaceLandmarkerOptions(base_options=BaseOptions(model_asset_path=A(1, "face_landmarker.task")), output_face_blendshapes=True); v = cv2.VideoCapture(0); kapali = 0
with vision.FaceLandmarker.create_from_options(O) as t:
    while v.isOpened():
        ok, k = v.read()
        if not ok: break
        r = t.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(k, cv2.COLOR_BGR2RGB)))
        s = {b.category_name: b.score for b in r.face_blendshapes[0]} if r.face_blendshapes else {}
        kapali = (kapali or time.time()) if min(s.get("eyeBlinkLeft", 0), s.get("eyeBlinkRight", 0)) > .5 else 0
        if kapali and time.time() - kapali > 1.5: print("\aUYAN! Mola ver.")
