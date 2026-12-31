"""Kuş sürüsü davranışı videosu

Kullanım: python kodlar/14-kucuk-ai/ai_suru.py
Kurulum: pip install numpy opencv-python
"""
import os, sys
os.makedirs("cikti", exist_ok=True)

import cv2, numpy as np
r = np.random.default_rng(0); n = 150; P = r.random((n, 2)) * (640, 480); V = r.normal(0, 2, (n, 2)); w = cv2.VideoWriter("cikti/suru.mp4", cv2.VideoWriter_fourcc(*"mp4v"), 25, (640, 480))
for _ in range(200):
    d = P[None] - P[:, None]; u = np.linalg.norm(d, axis=2); y = (u < 60) & (u > 0); c = np.maximum(y.sum(1, keepdims=True), 1); z = (u < 16) & (u > 0)
    V += .004 * (d * y[..., None]).sum(1) / c + .06 * ((V[None] * y[..., None]).sum(1) / c - V * (y.sum(1, keepdims=True) > 0)) - .06 * (d * z[..., None]).sum(1); h = np.linalg.norm(V, axis=1, keepdims=True); V *= np.clip(h, 2, 5) / h; P = (P + V) % (640, 480)
    k = np.full((480, 640, 3), 245, np.uint8)
    for p, v in zip(P, V): cv2.arrowedLine(k, tuple(p.astype(int).tolist()), tuple((p + v * 2.5).astype(int).tolist()), (150, 70, 20), 2, tipLength=.5)
    w.write(k)
w.release()
