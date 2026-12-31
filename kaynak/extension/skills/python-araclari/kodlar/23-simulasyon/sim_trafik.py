"""Sebepsiz trafik sıkışmasının oluşması

Kullanım: python kodlar/23-simulasyon/sim_trafik.py
Kurulum: pip install numpy matplotlib
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import matplotlib.pyplot as plt, numpy as np
r = np.random.default_rng(0); L, n = 200, int(A(1, "50")); x = np.sort(r.choice(L, n, replace=False)); v = np.zeros(n, int); G = np.zeros((200, L))
for t in range(200): b = (np.roll(x, -1) - x - 1) % L; v = np.minimum(np.minimum(v + 1, 5), b); v[(r.random(n) < .25) & (v > 0)] -= 1; x = (x + v) % L; G[t, x] = 1 + v
plt.imshow(G, cmap="magma", aspect="auto"); plt.xlabel("Yol"); plt.ylabel("Zaman"); plt.savefig("cikti/trafik.png"); print("Ortalama hız:", v.mean())
