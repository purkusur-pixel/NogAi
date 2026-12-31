"""Isının metal levhada yayılması

Kullanım: python kodlar/23-simulasyon/sim_isi.py
Kurulum: pip install numpy matplotlib
"""
import os, sys
os.makedirs("cikti", exist_ok=True)

import matplotlib.pyplot as plt, numpy as np
T = np.zeros((100, 100)); T[40:60, 40:60] = 100; f, a = plt.subplots(1, 4, figsize=(14, 4))
for i in range(1501):
    if i % 500 == 0: a[i // 500].imshow(T, cmap="inferno", vmax=100); a[i // 500].set_title(f"{i} adım")
    T[1:-1, 1:-1] += .24 * (T[2:, 1:-1] + T[:-2, 1:-1] + T[1:-1, 2:] + T[1:-1, :-2] - 4 * T[1:-1, 1:-1])
f.savefig("cikti/isi_yayilim.png")
