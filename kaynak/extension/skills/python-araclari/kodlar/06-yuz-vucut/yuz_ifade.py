"""Yüz ifadesi değerlerini (gülme, şaşırma) yazar

Kullanım: python kodlar/06-yuz-vucut/yuz_ifade.py [resim]
  resim: varsayılan ornek/yuz.jpg
Kurulum: pip install mediapipe
Gerekir: model dosyası (face_landmarker.task)
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import mediapipe as mp
from mediapipe.tasks.python import BaseOptions, vision
resim = A(1, "ornek/yuz.jpg"); O = vision.FaceLandmarkerOptions(base_options=BaseOptions(model_asset_path=A(2, "face_landmarker.task")), output_face_blendshapes=True)
with vision.FaceLandmarker.create_from_options(O) as t:
    for b in sorted(t.detect(mp.Image.create_from_file(resim)).face_blendshapes[0], key=lambda b: -b.score)[:8]: print(b.category_name, round(b.score, 2))
