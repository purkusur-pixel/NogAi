"""İki dalganın girişim deseni

Kullanım: python kodlar/23-simulasyon/sim_dalga.py [d] [l]
  d: varsayılan 2
  l: varsayılan 0.8
Kurulum: pip install numpy matplotlib
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import matplotlib.pyplot as plt, numpy as np
d = float(A(1, "2")); l = float(A(2, "0.8")); x, y = np.meshgrid(*[np.linspace(-8, 8, 600)] * 2); plt.imsave("cikti/girisim.png", sum(np.cos(2 * np.pi * np.hypot(x - s, y) / l) for s in (-d, d)), cmap="RdBu")
