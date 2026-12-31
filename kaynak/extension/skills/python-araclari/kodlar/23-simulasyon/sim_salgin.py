"""SIR salgın modeli

Kullanım: python kodlar/23-simulasyon/sim_salgin.py [R0] [gun]
  R0: varsayılan 2.5
  gun: varsayılan 7
Kurulum: pip install scipy numpy matplotlib
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import matplotlib.pyplot as plt, numpy as np
from scipy.integrate import odeint
R0 = float(A(1, "2.5")); gun = float(A(2, "7")); N = 1e6; g = 1 / gun; t = np.linspace(0, 180, 181); s = odeint(lambda y, t: [-R0 * g * y[0] * y[1] / N, R0 * g * y[0] * y[1] / N - g * y[1], g * y[1]], [N - 10, 10, 0], t); print(f"Zirve: {t[s[:, 1].argmax()]:.0f}. gün, {s[:, 1].max():,.0f} kişi"); plt.plot(t, s, label=["Duyarlı", "Hasta", "İyileşen"]); plt.legend(); plt.savefig("cikti/salgin.png")
