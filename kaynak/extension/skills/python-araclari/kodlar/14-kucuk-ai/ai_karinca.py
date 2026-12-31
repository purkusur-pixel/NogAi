"""Karınca kolonisiyle en kısa turu bulur

Kullanım: python kodlar/14-kucuk-ai/ai_karinca.py [n]
  n: varsayılan 20
Kurulum: pip install numpy matplotlib
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import matplotlib.pyplot as plt, numpy as np
r = np.random.default_rng(3); n = int(A(1, "20")); X = r.random((n, 2)); D = np.linalg.norm(X[:, None] - X[None], axis=2) + np.eye(n); F = np.ones((n, n)); en = (9e9, None)
for _ in range(80):
    T = []
    for _ in range(20):
        t = [int(r.integers(n))]
        while len(t) < n: p = F[t[-1]] / D[t[-1]] ** 3; p[t] = 0; t.append(int(r.choice(n, p=p / p.sum())))
        T.append((sum(D[a, b] for a, b in zip(t, t[1:] + t[:1])), t))
    F *= .6; en = min(en, min(T))
    for u, t in sorted(T)[:5]:
        for a, b in zip(t, t[1:] + t[:1]): F[a, b] += 1 / u; F[b, a] += 1 / u
print("Tur uzunluğu:", round(en[0], 3)); t = en[1] + en[1][:1]; plt.plot(*X[t].T, "o-"); plt.savefig("cikti/karinca.png")
