"""Projenin bitiş süresini Monte Carlo ile tahmin eder

Kullanım: python kodlar/23-simulasyon/sim_monte_carlo.py
Kurulum: pip install numpy
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import numpy as np
r = np.random.default_rng(0); I = [tuple(map(float, x.split("-"))) for x in A(1, "3-5-10,2-4-6,5-8-20").split(",")]; t = sum(r.triangular(a, b, c, 100000) for a, b, c in I); print(f"Ortalama {t.mean():.1f} gün | %50: {np.quantile(t, .5):.1f} | %90: {np.quantile(t, .9):.1f} güvenle söz verilebilir")
