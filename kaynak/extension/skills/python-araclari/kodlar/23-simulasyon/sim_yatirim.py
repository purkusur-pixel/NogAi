"""Düzenli birikimin olası sonuçları

Kullanım: python kodlar/23-simulasyon/sim_yatirim.py [ay] [tutar] [getiri] [oynak]
  ay: varsayılan 120
  tutar: varsayılan 1000
  getiri: varsayılan 0.05
  oynak: varsayılan 0.15
Kurulum: pip install numpy
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import numpy as np
r = np.random.default_rng(0); ay = int(A(1, "120")); tutar = float(A(2, "1000")); getiri = float(A(3, "0.05")); oynak = float(A(4, "0.15")); p = np.zeros(20000)
for _ in range(ay): p = (p + tutar) * np.exp(r.normal(getiri / 12 - oynak ** 2 / 24, oynak / 12 ** .5, 20000))
print(f"Yatırılan: {ay * tutar:,.0f}\nKötü %10: {np.quantile(p, .1):,.0f} | Orta: {np.median(p):,.0f} | İyi %10: {np.quantile(p, .9):,.0f}\n(Varsayımlara dayalı örnek, yatırım tavsiyesi değildir)")
