"""Kütüphanesiz sinir ağı (XOR öğrenir)

Kullanım: python kodlar/13-derin-ogrenme/dl_sinir_agi_sifirdan.py
Kurulum: pip install numpy
"""
import os, sys


import numpy as np
r = np.random.default_rng(1); X = np.array([[0, 0], [0, 1], [1, 0], [1, 1]]); y = np.array([[0], [1], [1], [0]]); W1, b1, W2, b2 = r.normal(size=(2, 8)), np.zeros(8), r.normal(size=(8, 1)), np.zeros(1); s = lambda v: 1 / (1 + np.exp(-v))
for _ in range(5000): h = np.tanh(X @ W1 + b1); o = s(h @ W2 + b2); d = o - y; g = d @ W2.T * (1 - h ** 2); W2 -= .1 * h.T @ d; b2 -= .1 * d.sum(0); W1 -= .1 * X.T @ g; b1 -= .1 * g.sum(0)
print(o.round(3).ravel())
