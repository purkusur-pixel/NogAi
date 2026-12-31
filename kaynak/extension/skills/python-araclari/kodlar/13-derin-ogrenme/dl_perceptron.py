"""Tek nöronlu perceptron

Kullanım: python kodlar/13-derin-ogrenme/dl_perceptron.py
Kurulum: pip install numpy
"""
import os, sys


import numpy as np
r = np.random.default_rng(0); X = r.normal(size=(200, 2)); y = (X @ [2, -1] > .3).astype(int); w = np.zeros(3); Z = np.c_[X, np.ones(200)]
for tur in range(50):
    h = 0
    for x, t in zip(Z, y): e = t - (x @ w > 0); w += e * x; h += abs(e)
    if h == 0: break
print("Tur:", tur + 1, "| Doğruluk:", ((Z @ w > 0) == y).mean())
