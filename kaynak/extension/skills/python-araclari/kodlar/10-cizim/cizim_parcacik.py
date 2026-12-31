"""Havai fişek parçacık animasyonu

Kullanım: python kodlar/10-cizim/cizim_parcacik.py
Kurulum: pip install numpy opencv-python
"""
import os, sys
os.makedirs("cikti", exist_ok=True)

import cv2, numpy as np
r = np.random.default_rng(1); v = cv2.VideoWriter("cikti/parcacik.mp4", cv2.VideoWriter_fourcc(*"mp4v"), 30, (640, 480)); k = np.zeros((480, 640, 3), np.uint8); P = []
for i in range(120):
    if i % 25 == 0: a = r.uniform(0, 6.28, 150); h = r.uniform(1, 6, 150); P.append([np.c_[np.full(150, r.integers(150, 490)), np.full(150, 160.)], np.c_[h * np.cos(a), h * np.sin(a)], tuple(int(c) for c in r.integers(90, 255, 3))])
    k = (k * .9).astype(np.uint8)
    for p in P:
        p[0] += p[1]; p[1][:, 1] += .08
        for x, y in p[0].astype(int): cv2.circle(k, (int(x), int(y)), 1, p[2], -1)
    v.write(k)
v.release()
