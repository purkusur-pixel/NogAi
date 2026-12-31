"""Hava dirençli eğik atış

Kullanım: python kodlar/23-simulasyon/sim_egik_atis.py [v]
  v: varsayılan 40
Kurulum: pip install numpy matplotlib
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import matplotlib.pyplot as plt, numpy as np
v = float(A(1, "40")); 
for a in (30, 45, 60):
    for k, b in ((0, "--"), (.01, "-")):
        p, h = np.zeros(2), v * np.array([np.cos(np.radians(a)), np.sin(np.radians(a))]); Y = [p]
        while p[1] >= 0: h = h + .005 * (np.array([0, -9.81]) - k * np.linalg.norm(h) * h); p = p + .005 * h; Y.append(p)
        plt.plot(*np.array(Y).T, b, label=f"{a}° {'dirençli' if k else 'dirençsiz'}"); print(f"{a}° {'dirençli ' if k else 'dirençsiz'} menzil: {p[0]:.1f} m")
plt.legend(); plt.savefig("cikti/atis.png")
