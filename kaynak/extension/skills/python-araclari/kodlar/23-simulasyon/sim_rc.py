"""RC devresinin dolma eğrisi

Kullanım: python kodlar/23-simulasyon/sim_rc.py [V]
  V: varsayılan 10000
Kurulum: pip install numpy matplotlib
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import matplotlib.pyplot as plt, numpy as np
R, C, V = float(A(1, "10000")), float(A(2, "0.0001")), float(A(3, "5")); t = np.linspace(0, 6 * R * C, 300); plt.plot(t, V * (1 - np.exp(-t / R / C))); plt.axvline(R * C, ls="--"); plt.xlabel("sn"); plt.ylabel("V"); plt.savefig("cikti/rc.png"); print("Zaman sabiti:", R * C, "sn")
