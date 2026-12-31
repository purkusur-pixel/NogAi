"""Gürültülü ölçümü Kalman filtresiyle düzeltir

Kullanım: python kodlar/22-matematik/mat_kalman.py
Kurulum: pip install numpy matplotlib
"""
import os, sys
os.makedirs("cikti", exist_ok=True)

import matplotlib.pyplot as plt, numpy as np
r = np.random.default_rng(0); g = np.cumsum(np.full(100, .5)); z = g + r.normal(0, 3, 100); x, P = np.array([z[0], 0.]), np.eye(2) * 10; F, H = np.array([[1, 1], [0, 1]]), np.array([[1., 0]]); s = []
for o in z: x = F @ x; P = F @ P @ F.T + np.eye(2) * .001; K = P @ H.T / (H @ P @ H.T + 9); x = x + K[:, 0] * (o - x[0]); P = (np.eye(2) - K @ H) @ P; s.append(x[0])
print("Ham hata:", np.abs(z - g).mean().round(2), "| Filtreli:", np.abs(s - g).mean().round(2)); plt.plot(z, ".", label="Ölçüm"); plt.plot(s, label="Kalman"); plt.legend(); plt.savefig("cikti/kalman.png")
