"""Kirişin sehimini hesaplar

Kullanım: python kodlar/23-simulasyon/sim_kopru.py [I]
  I: varsayılan 6
Kurulum: pip install numpy matplotlib
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import matplotlib.pyplot as plt, numpy as np
L, q, E, I = float(A(1, "6")), float(A(2, "5000")), 210e9, float(A(3, "8e-6")); x = np.linspace(0, L, 200); y = q * x * (L ** 3 - 2 * L * x ** 2 + x ** 3) / (24 * E * I); print(f"En büyük sehim {y.max() * 1000:.1f} mm, moment {q * L ** 2 / 8 / 1000:.1f} kNm (ön hesap, mühendis onayı gerekir)"); plt.plot(x, -y * 1000); plt.ylabel("mm"); plt.savefig("cikti/kiris.png")
