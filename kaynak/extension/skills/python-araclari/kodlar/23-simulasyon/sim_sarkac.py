"""Çift sarkaç kaosunun videosu

Kullanım: python kodlar/23-simulasyon/sim_sarkac.py
Kurulum: pip install numpy scipy matplotlib
"""
import os, sys
os.makedirs("cikti", exist_ok=True)

import matplotlib.pyplot as plt, numpy as np
from matplotlib.animation import FFMpegWriter, FuncAnimation
from scipy.integrate import solve_ivp
def f(t, s): a, w, b, v = s; d = a - b; p = 3 - np.cos(2 * d); return w, (-9.81 * (3 * np.sin(a) + np.sin(a - 2 * b)) - 2 * np.sin(d) * (v * v + w * w * np.cos(d))) / p, v, 2 * np.sin(d) * (2 * w * w + 2 * 9.81 * np.cos(a) + v * v * np.cos(d)) / p
s = solve_ivp(f, (0, 12), [2.2, 0, 2.5, 0], t_eval=np.arange(0, 12, .04), rtol=1e-8).y; x1, y1 = np.sin(s[0]), -np.cos(s[0]); x2, y2 = x1 + np.sin(s[2]), y1 - np.cos(s[2]); g, a = plt.subplots(figsize=(5, 5)); a.set(xlim=(-2.2, 2.2), ylim=(-2.2, 2.2), aspect="equal"); c, = a.plot([], [], "o-", lw=2); z, = a.plot([], [], lw=1, alpha=.5)
def k(i): c.set_data([0, x1[i], x2[i]], [0, y1[i], y2[i]]); z.set_data(x2[max(i - 80, 0):i], y2[max(i - 80, 0):i])
FuncAnimation(g, k, len(x1)).save("cikti/sarkac.mp4", FFMpegWriter(25))
