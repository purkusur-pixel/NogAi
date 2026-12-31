"""İki eklemli robot kolun açılarını bulur

Kullanım: python kodlar/23-simulasyon/sim_robot_kol.py [y]
  y: varsayılan 1.2
Kurulum: pip install numpy matplotlib
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import matplotlib.pyplot as plt, numpy as np
x, y = float(A(1, "1.2")), float(A(2, "0.8")); a, b = 1., .9; c = (x * x + y * y - a * a - b * b) / (2 * a * b)
if abs(c) > 1: raise SystemExit("Hedef kolun erişemeyeceği yerde")
q = np.arccos(c); p = np.arctan2(y, x) - np.arctan2(b * np.sin(q), a + b * c); print("Eklem açıları:", np.degrees([p, q]).round(1)); plt.plot([0, a * np.cos(p), x], [0, a * np.sin(p), y], "o-", lw=5); plt.axis("equal"); plt.savefig("cikti/robot.png")
