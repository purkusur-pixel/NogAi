"""Molekül çubuk-top çizimi (su, metan)

Kullanım: python kodlar/10-cizim/cizim_molekul.py
Kurulum: pip install matplotlib
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import matplotlib.pyplot as plt
M = {"su": ([("O", 0, 0), ("H", -.8, -.6), ("H", .8, -.6)], [(0, 1), (0, 2)]), "metan": ([("C", 0, 0), ("H", 0, 1), ("H", 1, 0), ("H", 0, -1), ("H", -1, 0)], [(0, i) for i in range(1, 5)])}; a, b = M[A(1, "su")]; f, x = plt.subplots()
for i, j in b: x.plot([a[i][1], a[j][1]], [a[i][2], a[j][2]], "k", lw=6, zorder=1)
for e, p, q in a: x.scatter(p, q, 3500, {"O": "#e33", "H": "#eee", "C": "#555"}[e], edgecolors="k", zorder=2); x.text(p, q, e, ha="center", va="center", fontsize=20, zorder=3)
x.set_aspect("equal"); x.margins(.4); x.axis("off"); f.savefig("cikti/molekul.png", dpi=150)
