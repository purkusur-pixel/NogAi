"""Sıralama algoritmasını canlı gösterir

Kullanım: python kodlar/25-algoritma/alg_siralama_video.py
Kurulum: pip install numpy opencv-python
"""
import os, sys
os.makedirs("cikti", exist_ok=True)

import cv2, numpy as np
a = np.random.default_rng(0).permutation(40) + 1; v = cv2.VideoWriter("cikti/siralama.mp4", cv2.VideoWriter_fourcc(*"mp4v"), 60, (640, 360))
def kare(i=-1):
    k = np.full((360, 640, 3), 255, np.uint8)
    for j, x in enumerate(a): cv2.rectangle(k, (j * 16 + 1, 360 - int(x) * 8), (j * 16 + 14, 360), (40, 40, 230) if j == i else (208, 95, 31), -1)
    v.write(k)
for i in range(len(a)):
    for j in range(len(a) - 1 - i):
        if a[j] > a[j + 1]: a[j], a[j + 1] = int(a[j + 1]), int(a[j]); kare(j + 1)
[kare() for _ in range(60)]; v.release()
