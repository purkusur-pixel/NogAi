"""Ağırlık sınırında en değerli eşyaları seçer

Kullanım: python kodlar/25-algoritma/alg_sirt_cantasi.py [W]
  W: varsayılan 5
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

E = [(a, int(k), int(d)) for a, k, d in (e.split(":") for e in A(1, "laptop:3:2000,kamera:1:1500,kitap:2:300,çadır:4:1600").split(","))]; W = int(A(2, "5")); T = [(0, [])] * (W + 1)
for a, k, d in E:
    for w in range(W, k - 1, -1): T[w] = max(T[w], (T[w - k][0] + d, T[w - k][1] + [a]))
print("Değer:", T[W][0], "| Seçilen:", T[W][1])
