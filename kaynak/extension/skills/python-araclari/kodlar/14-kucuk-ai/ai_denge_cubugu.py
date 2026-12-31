"""Deneyerek çubuğu dengede tutmayı öğrenir

Kullanım: python kodlar/14-kucuk-ai/ai_denge_cubugu.py
Kurulum: pip install numpy
"""
import os, sys


import numpy as np
r = np.random.default_rng(0)
def dene(w, n=500):
    x, v, a, h = r.uniform(-.05, .05, 4)
    for t in range(n):
        F = 10 if w @ [x, v, a, h] > 0 else -10; s, c = np.sin(a), np.cos(a); g = (F + .05 * h * h * s) / 1.1; ai = (9.8 * s - c * g) / (.5 * (4 / 3 - .1 * c * c / 1.1)); x, v, a, h = x + .02 * v, v + .02 * (g - .05 * ai * c / 1.1), a + .02 * h, h + .02 * ai
        if abs(x) > 2.4 or abs(a) > .21: return t
    return n
w = np.zeros(4); en = 0
for i in range(300):
    y = w + r.normal(0, 1, 4); p = np.mean([dene(y) for _ in range(5)])
    if p > en: w, en = y, p; print(f"Deneme {i}: {p:.0f} adım")
    if en >= 500: print("Öğrendi! Ağırlıklar:", w.round(2)); break
