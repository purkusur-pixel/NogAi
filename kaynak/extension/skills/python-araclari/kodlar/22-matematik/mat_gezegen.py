"""Gezegenlerin bugünkü yaklaşık yerini çizer

Kullanım: python kodlar/22-matematik/mat_gezegen.py
Kurulum: pip install matplotlib numpy
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import matplotlib.pyplot as plt, numpy as np
from datetime import date
G = {"Merkür": (.39, 87.97, 252.3), "Venüs": (.72, 224.7, 182), "Dünya": (1, 365.26, 100.5), "Mars": (1.52, 687, 355.4), "Jüpiter": (5.2, 4332.6, 34.4), "Satürn": (9.5, 10759, 50)}; gun = (date.fromisoformat(A(1, date.today().isoformat())) - date(2000, 1, 1)).days; a = plt.subplot(polar=True)
for ad, (u, p, b) in G.items(): c = np.radians(b + 360 * gun / p); r = np.sqrt(u); a.plot(np.linspace(0, 6.29, 200), [r] * 200, color="#ddd"); a.plot(c, r, "o"); a.text(c, r + .15, ad)
a.set_yticks([]); plt.savefig("cikti/gezegen.png", dpi=150)
