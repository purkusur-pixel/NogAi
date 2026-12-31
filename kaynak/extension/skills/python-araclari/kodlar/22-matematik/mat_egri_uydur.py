"""Ölçümlere eğri uydurur

Kullanım: python kodlar/22-matematik/mat_egri_uydur.py
Kurulum: pip install scipy numpy matplotlib
"""
import os, sys
os.makedirs("cikti", exist_ok=True)

import matplotlib.pyplot as plt, numpy as np
from scipy.optimize import curve_fit
r = np.random.default_rng(0); x = np.linspace(0, 5, 40); y = 3 * np.exp(-.8 * x) + .5 + r.normal(0, .08, 40); f = lambda x, a, b, c: a * np.exp(-b * x) + c; p, k = curve_fit(f, x, y, (1, 1, 0)); print("a, b, c =", p.round(3), "±", np.sqrt(np.diag(k)).round(3)); plt.plot(x, y, "o", x, f(x, *p)); plt.savefig("cikti/egri.png")
