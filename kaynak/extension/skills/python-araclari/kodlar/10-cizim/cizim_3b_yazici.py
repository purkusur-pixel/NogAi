"""3B yazıcı için vazo modeli (STL)

Kullanım: python kodlar/10-cizim/cizim_3b_yazici.py
Kurulum: pip install numpy-stl numpy
"""
import os, sys
os.makedirs("cikti", exist_ok=True)

import numpy as np
from stl import mesh
N, M = 60, 40; t = np.linspace(0, 2 * np.pi, N, endpoint=False); P = np.array([[(20 + 6 * np.sin(h / 8) + 1.5 * np.cos(6 * a + h / 10)) * f(a) for f in (np.cos, np.sin)] + [h] for h in np.linspace(0, 80, M) for a in t]); U = [[P[0] * 0, P[(i + 1) % N], P[i]] for i in range(N)]
for j in range(M - 1):
    for i in range(N): a, b = j * N + i, j * N + (i + 1) % N; U += [[P[a], P[b], P[a + N]], [P[b], P[b + N], P[a + N]]]
m = mesh.Mesh(np.zeros(len(U), mesh.Mesh.dtype)); m.vectors = np.array(U); m.save("cikti/vazo.stl"); print("Dilimleyicide 'vazo modu' ile basın")
