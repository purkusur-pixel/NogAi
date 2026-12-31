"""Spirograf deseni

Kullanım: python kodlar/10-cizim/cizim_spirograf.py [d]
  d: varsayılan 105
Kurulum: pip install numpy matplotlib
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import matplotlib.pyplot as plt, numpy as np
R, r, d = float(A(1, "105")), float(A(2, "62")), float(A(3, "80")); t = np.linspace(0, 2 * np.pi * 62, 20000); plt.figure(figsize=(6, 6)); plt.plot((R - r) * np.cos(t) + d * np.cos((R - r) / r * t), (R - r) * np.sin(t) - d * np.sin((R - r) / r * t), lw=.5); plt.axis("off"); plt.savefig("cikti/spirograf.png", dpi=200)
