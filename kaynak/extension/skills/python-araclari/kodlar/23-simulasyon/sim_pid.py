"""PID ile sıcaklık denetimi

Kullanım: python kodlar/23-simulasyon/sim_pid.py [hedef]
  hedef: varsayılan 22
Kurulum: pip install matplotlib
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import matplotlib.pyplot as plt
hedef = float(A(1, "22")); T, i, o, Y = 10., 0., 0., []
for t in range(300): h = hedef - T; i = min(max(i + h * .1, -50), 50); g = min(max(8 * h + 1.5 * i + 2 * (h - o) / .1, 0), 100); o = h; T += .1 * (g * .08 - (T - 10) * .15); Y.append(T)
print("Son sıcaklık:", round(T, 2)); plt.plot(Y); plt.axhline(hedef, ls="--"); plt.savefig("cikti/pid.png")
