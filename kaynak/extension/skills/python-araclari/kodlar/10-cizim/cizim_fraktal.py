"""Mandelbrot fraktalı

Kullanım: python kodlar/10-cizim/cizim_fraktal.py
Kurulum: pip install numpy matplotlib
"""
import os, sys
os.makedirs("cikti", exist_ok=True)

import matplotlib.pyplot as plt, numpy as np
c = np.linspace(-2.1, .6, 900) + 1j * np.linspace(-1.2, 1.2, 800)[:, None]; z = np.zeros_like(c); n = np.zeros(c.shape)
for _ in range(80): m = abs(z) < 4; z[m] = z[m] ** 2 + c[m]; n += m
plt.imsave("cikti/mandelbrot.png", n, cmap="magma")
