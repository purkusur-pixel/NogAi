"""Tavşan ve tilki sayısının dengesi

Kullanım: python kodlar/23-simulasyon/sim_av_avci.py
Kurulum: pip install scipy numpy matplotlib
"""
import os, sys
os.makedirs("cikti", exist_ok=True)

import matplotlib.pyplot as plt, numpy as np
from scipy.integrate import odeint
t = np.linspace(0, 60, 1000); s = odeint(lambda y, t: [y[0] * (.6 - .025 * y[1]), y[1] * (.01 * y[0] - .4)], [60, 10], t); plt.plot(t, s, label=["Tavşan", "Tilki"]); plt.legend(); plt.savefig("cikti/avci.png")
