"""Yaşam Oyunu hücre simülasyonu (Conway)

Kullanım: python kodlar/23-simulasyon/sim_yasam.py
Kurulum: pip install numpy opencv-python scipy
"""
import os, sys
os.makedirs("cikti", exist_ok=True)

import cv2, numpy as np
from scipy.signal import convolve2d
r = np.random.default_rng(0); h = (r.random((90, 120)) < .25).astype(np.uint8); v = cv2.VideoWriter("cikti/yasam.mp4", cv2.VideoWriter_fourcc(*"mp4v"), 12, (720, 540)); K = np.array([[1, 1, 1], [1, 0, 1], [1, 1, 1]])
for _ in range(150): v.write(cv2.cvtColor(cv2.resize(h * 255, (720, 540), interpolation=0), cv2.COLOR_GRAY2BGR)); n = convolve2d(h, K, "same", "wrap"); h = ((n == 3) | ((n == 2) & (h == 1))).astype(np.uint8)
v.release()
