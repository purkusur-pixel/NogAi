"""Güneş panelinin yıllık üretimi

Kullanım: python kodlar/23-simulasyon/sim_gunes.py [verim]
  verim: varsayılan 39.9
Kurulum: pip install numpy
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import numpy as np
e, kw, aci, verim = float(A(1, "39.9")), float(A(2, "5")), float(A(3, "30")), .75; f, b = np.radians(e), np.radians(aci); T = 0
for g in range(1, 366):
    d = np.radians(23.45 * np.sin(2 * np.pi * (284 + g) / 365)); h = np.radians(np.arange(-90, 91, 3)); z = np.sin(f) * np.sin(d) + np.cos(f) * np.cos(d) * np.cos(h); i = np.sin(f - b) * np.sin(d) + np.cos(f - b) * np.cos(d) * np.cos(h); m = np.maximum(z, .01); T += np.sum(np.where(z > 0, np.maximum(i, 0) * .7 ** (m ** -.678), 0)) * .2 * 1.1
print(f"Yılda yaklaşık {T * kw * verim * .65:,.0f} kWh (bulut payı kabaca 0.65)")
