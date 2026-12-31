"""Engelden kaçmayı evrimle öğrenen noktalar

Kullanım: python kodlar/14-kucuk-ai/ai_hedef_evrim.py
Kurulum: pip install numpy matplotlib
"""
import os, sys
os.makedirs("cikti", exist_ok=True)

import matplotlib.pyplot as plt, numpy as np
r = np.random.default_rng(0); N, T = 200, 60; G = r.normal(0, .02, (N, T, 2))
def kos(G):
    p = np.zeros((N, T + 1, 2)); a = np.ones(N, bool)
    for t in range(T): p[:, t + 1] = p[:, t] + a[:, None] * np.clip(G[:, :t + 1].sum(1), -.05, .05); q = p[:, t + 1]; a &= ~((abs(q[:, 0] - .5) < .05) & (abs(q[:, 1]) < .3))
    return p, np.linalg.norm(p[:, -1] - (1, 0), axis=1) + (~a) * .5
for _ in range(120): p, u = kos(G); s = u.argsort()[:20]; G = G[r.choice(s, N)] + r.normal(0, .004, G.shape) * (r.random((N, T, 1)) < .2); G[:5] = G[:5]
p, u = kos(G); i = u.argmin(); plt.plot(*p[u.argsort()[:15]].transpose(2, 1, 0), alpha=.4); plt.gca().add_patch(plt.Rectangle((.45, -.3), .1, .6, color="k")); plt.plot(1, 0, "r*", ms=18); plt.savefig("cikti/evrim.png"); print("Hedefe uzaklık:", round(float(u[i]), 3))
