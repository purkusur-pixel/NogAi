"""Orman yangını yayılması

Kullanım: python kodlar/23-simulasyon/sim_orman.py
Kurulum: pip install numpy matplotlib
"""
import os, sys
os.makedirs("cikti", exist_ok=True)

import matplotlib.pyplot as plt, numpy as np
r = np.random.default_rng(1)
for y in (.4, .55, .6, .65, .8):
    O = (r.random((150, 150)) < y).astype(int); T = O.sum(); O[:, 0][O[:, 0] == 1] = 2
    while (O == 2).any(): a = np.pad(O == 2, 1); k = (a[2:, 1:-1] | a[:-2, 1:-1] | a[1:-1, 2:] | a[1:-1, :-2]) & (O == 1); O[O == 2] = 3; O[k] = 2
    print(f"Ağaç yoğunluğu %{y * 100:.0f} -> yanan %{(O == 3).sum() / T * 100:.0f}"); plt.imsave(f"cikti/yangin_{int(y * 100)}.png", O, cmap="inferno")
