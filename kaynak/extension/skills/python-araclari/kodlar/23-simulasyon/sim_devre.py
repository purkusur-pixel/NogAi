"""Dirençli devreyi çözer

Kullanım: python kodlar/23-simulasyon/sim_devre.py [V]
  V: varsayılan 12
Kurulum: pip install numpy
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import numpy as np
# parça: düğüm-düğüm:ohm, 0 toprak; kaynak 1. düğümde
V = float(A(2, "12")); P = [(int(a), int(b), float(r)) for p in A(1, "1-2:100,2-0:200,2-3:50,3-0:150").split(",") for d, r in [p.split(":")] for a, b in [d.split("-")]]; n = max(max(a, b) for a, b, _ in P) + 1; G = np.zeros((n, n))
for a, b, r in P: G[a, a] += 1 / r; G[b, b] += 1 / r; G[a, b] -= 1 / r; G[b, a] -= 1 / r
s = np.zeros(n); G[0] = np.eye(n)[0]; G[1] = np.eye(n)[1]; s[1] = V; u = np.linalg.solve(G, s); print("Gerilimler:", u.round(2)); [print(f"{a}-{b}: {(u[a] - u[b]) / r * 1000:.1f} mA") for a, b, r in P]
